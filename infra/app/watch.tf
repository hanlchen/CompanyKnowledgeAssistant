# Numbers, alarms and a dashboard from the API's log. The limits are those in src/rag/stats.py.
locals {
  metrics = {
    answered    = { pattern = "{ $.event = \"answered\" }", value = "1" }
    refused     = { pattern = "{ $.event = \"answered\" && $.refused = \"*\" }", value = "1" }
    failed      = { pattern = "{ $.event = \"request failed\" }", value = "1" }
    seconds     = { pattern = "{ $.event = \"answered\" }", value = "$.seconds.total" }
    dollars     = { pattern = "{ $.event = \"answered\" }", value = "$.usd" }
    helpful     = { pattern = "{ $.event = \"rated\" && $.helpful IS TRUE }", value = "1" }
    not_helpful = { pattern = "{ $.event = \"rated\" && $.helpful IS FALSE }", value = "1" }
    security    = { pattern = "{ $.event = \"SECURITY*\" }", value = "1" }
  }

  simple_alarms = {
    security = { metric = "security", statistic = "Sum", period = 60, above = 0, text = "A search result got past the access filter" }
    slow     = { metric = "seconds", statistic = "p95", period = 900, above = 15, text = "The slowest 5% of answers take over 15 seconds" }
    cost     = { metric = "dollars", statistic = "Sum", period = 86400, above = 0.4, text = "A day cost over $0.40. The app stops at $0.50" }
  }

  # A share is only judged after 20 questions or ratings.
  share_alarms = {
    failed      = { part = "failed", rest = "answered", all = "part + rest", above = 0.05, text = "Over 5% of questions failed" }
    refused     = { part = "refused", rest = "answered", all = "rest", above = 0.3, text = "Over 30% of questions were refused" }
    not_helpful = { part = "not_helpful", rest = "helpful", all = "part + rest", above = 0.2, text = "Over 20% of ratings are thumbs down" }
  }
}

resource "aws_cloudwatch_log_metric_filter" "api" {
  for_each       = local.metrics
  name           = each.key
  log_group_name = aws_cloudwatch_log_group.task["api"].name
  pattern        = each.value.pattern

  metric_transformation {
    namespace = local.name
    name      = each.key
    value     = each.value.value
  }
}

resource "aws_cloudwatch_metric_alarm" "simple" {
  for_each            = local.simple_alarms
  alarm_name          = "${local.name}-${each.key}"
  alarm_description   = each.value.text
  namespace           = local.name
  metric_name         = each.value.metric
  statistic           = each.value.statistic == "Sum" ? "Sum" : null
  extended_statistic  = each.value.statistic == "Sum" ? null : each.value.statistic
  period              = each.value.period
  evaluation_periods  = 1
  threshold           = each.value.above
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
}

resource "aws_cloudwatch_metric_alarm" "share" {
  for_each            = local.share_alarms
  alarm_name          = "${local.name}-${each.key}"
  alarm_description   = each.value.text
  evaluation_periods  = 1
  threshold           = each.value.above
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"

  metric_query {
    id          = "share"
    label       = each.value.text
    return_data = true
    expression  = "IF(${replace(replace(each.value.all, "part", "FILL(part, 0)"), "rest", "FILL(rest, 0)")} >= 20, FILL(part, 0) / (${replace(replace(each.value.all, "part", "FILL(part, 0)"), "rest", "FILL(rest, 0)")}), 0)"
  }

  dynamic "metric_query" {
    for_each = { part = each.value.part, rest = each.value.rest }
    content {
      id = metric_query.key
      metric {
        namespace   = local.name
        metric_name = metric_query.value
        stat        = "Sum"
        period      = 3600
      }
    }
  }
}

resource "aws_cloudwatch_dashboard" "app" {
  dashboard_name = local.name
  dashboard_body = jsonencode({
    widgets = concat(
      [{
        type       = "alarm", x = 0, y = 0, width = 24, height = 3
        properties = { title = "Alarms", alarms = concat([for a in aws_cloudwatch_metric_alarm.simple : a.arn], [for a in aws_cloudwatch_metric_alarm.share : a.arn]) }
      }],
      [for n, chart in [
        { title = "Questions", stat = "Sum", metrics = ["answered", "refused", "failed"] },
        { title = "Ratings", stat = "Sum", metrics = ["helpful", "not_helpful"] },
        { title = "Dollars", stat = "Sum", metrics = ["dollars"] },
        ] : {
        type = "metric", x = n * 8, y = 3, width = 8, height = 6
        properties = {
          title = chart.title, region = local.region, stat = chart.stat, period = 300
          view  = "timeSeries", metrics = [for m in chart.metrics : [local.name, m]]
        }
      }],
      [{
        type = "log", x = 0, y = 9, width = 24, height = 6
        properties = {
          title = "Seconds per step: median and slowest 5%", region = local.region, view = "table"
          query = join(" | ", [
            "SOURCE '${aws_cloudwatch_log_group.task["api"].name}'",
            "filter event = 'answered'",
            "stats count() as questions, ${join(", ", [for s in ["rewrite", "search", "rerank", "read", "answer", "total"] : "pct(seconds.${s}, 50) as ${s}_median, pct(seconds.${s}, 95) as ${s}_slow"])}",
          ])
        }
      }],
    )
  })
}
