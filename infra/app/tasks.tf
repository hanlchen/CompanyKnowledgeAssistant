resource "aws_cloudwatch_log_group" "task" {
  for_each          = toset(["api", "chat"])
  name              = "/${local.name}/${each.key}"
  retention_in_days = 3
}

resource "aws_ecs_cluster" "app" {
  name = local.name
}

locals {
  containers = {
    api = {
      cpu     = 2048
      memory  = 4096
      port    = 8000
      command = ["python", "-m", "rag.api.serve"]
      environment = {
        RAG_LOGIN_ISSUER = local.issuer
        RAG_LOGIN_CLIENT = aws_cognito_user_pool_client.app.id
      }
      secrets = []
      target  = aws_lb_target_group.api.arn
      group   = aws_security_group.api.id
      role    = aws_iam_role.api.arn
    }
    chat = {
      cpu     = 512
      memory  = 1024
      port    = 8501
      command = ["python", "-m", "rag.chat.start"]
      environment = {
        RAG_API_URL      = "http://${aws_lb.app.dns_name}:8000"
        RAG_HOST         = local.host
        RAG_SECRETS_FILE = "/tmp/secrets.toml"
      }
      # A new version number makes the task start again with the new value.
      secrets = [{ name = "RAG_LOGIN", valueFrom = aws_ssm_parameter.login.arn }]
      target  = aws_lb_target_group.chat.arn
      group   = aws_security_group.chat.id
      role    = null
    }
  }
}

resource "aws_ecs_task_definition" "app" {
  for_each                 = local.containers
  family                   = "${local.name}-${each.key}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = each.value.cpu
  memory                   = each.value.memory
  execution_role_arn       = aws_iam_role.start[each.key].arn
  task_role_arn            = each.value.role

  runtime_platform {
    cpu_architecture        = "ARM64"
    operating_system_family = "LINUX"
  }

  volume {
    name = "tmp"
  }

  container_definitions = jsonencode([{
    name                   = each.key
    image                  = local.image
    essential              = true
    command                = each.value.command
    readonlyRootFilesystem = true
    portMappings           = [{ containerPort = each.value.port, protocol = "tcp" }]
    environment            = [for name, value in each.value.environment : { name = name, value = value }]
    secrets                = each.value.secrets
    mountPoints            = [{ sourceVolume = "tmp", containerPath = "/tmp", readOnly = false }]
    linuxParameters        = { initProcessEnabled = true }
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.task[each.key].name
        awslogs-region        = local.region
        awslogs-stream-prefix = each.key
      }
    }
  }])
}

resource "aws_ecs_service" "app" {
  for_each                          = local.containers
  name                              = each.key
  cluster                           = aws_ecs_cluster.app.id
  task_definition                   = aws_ecs_task_definition.app[each.key].arn
  desired_count                     = 1
  launch_type                       = "FARGATE"
  health_check_grace_period_seconds = 300 # The API first warms up the model.

  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [each.value.group]
    assign_public_ip = true # Only for calls to the outside. See network.tf.
  }

  load_balancer {
    target_group_arn = each.value.target
    container_name   = each.key
    container_port   = each.value.port
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = false
  }

  lifecycle {
    ignore_changes = [desired_count] # Scaling and the automatic stop change it.
  }

  depends_on = [
    aws_iam_role_policy.api,
    aws_iam_role_policy.start,
    aws_lb_listener.api,
    aws_lb_listener.chat,
    aws_route_table_association.public,
  ]
}

resource "aws_appautoscaling_target" "app" {
  for_each           = { api = 2, chat = 1 }
  service_namespace  = "ecs"
  scalable_dimension = "ecs:service:DesiredCount"
  resource_id        = "service/${aws_ecs_cluster.app.name}/${aws_ecs_service.app[each.key].name}"
  min_capacity       = 1
  max_capacity       = each.value
  # After an automatic stop, an apply with a new stop time starts the tasks again.
}

# One task answers about 800 questions a minute in the load test. The processor stays quiet while
# it waits for the models, so it would be a poor signal.
resource "aws_appautoscaling_policy" "api" {
  name               = "questions-per-task"
  policy_type        = "TargetTrackingScaling"
  service_namespace  = "ecs"
  scalable_dimension = aws_appautoscaling_target.app["api"].scalable_dimension
  resource_id        = aws_appautoscaling_target.app["api"].resource_id

  target_tracking_scaling_policy_configuration {
    target_value = 400
    predefined_metric_specification {
      predefined_metric_type = "ALBRequestCountPerTarget"
      resource_label         = "${aws_lb.app.arn_suffix}/${aws_lb_target_group.api.arn_suffix}"
    }
  }
}

# Stops the hourly cost of the tasks, even if nobody remembers to.
resource "aws_appautoscaling_scheduled_action" "stop" {
  for_each           = aws_appautoscaling_target.app
  name               = "stop-${each.key}"
  service_namespace  = each.value.service_namespace
  scalable_dimension = each.value.scalable_dimension
  resource_id        = each.value.resource_id
  schedule           = "at(${formatdate("YYYY-MM-DD'T'hh:mm:ss", var.stop_at)})"

  scalable_target_action {
    min_capacity = 0
    max_capacity = 0
  }

  lifecycle {
    precondition {
      condition     = timecmp(var.stop_at, plantimestamp()) > 0
      error_message = "The stop time has passed, so nothing would stop the tasks."
    }
  }
}
