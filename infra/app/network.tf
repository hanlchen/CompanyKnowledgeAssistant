data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_ec2_managed_prefix_list" "cloudfront" {
  name = "com.amazonaws.global.cloudfront.origin-facing"
}

resource "aws_vpc" "app" {
  cidr_block           = "10.20.0.0/16"
  enable_dns_hostnames = true
  tags                 = { Name = local.name }
}

# AWS makes this group by itself. Without rules, nothing can use it.
resource "aws_default_security_group" "none" {
  vpc_id = aws_vpc.app.id
}

# The load balancer lives here. No route to the internet.
resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.app.id
  cidr_block        = cidrsubnet(aws_vpc.app.cidr_block, 8, count.index)
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags              = { Name = "${local.name}-private-${count.index}" }
}

# The tasks live here. Their public IP is only for calls to the outside, instead of a NAT gateway.
resource "aws_subnet" "public" {
  count             = 2
  vpc_id            = aws_vpc.app.id
  cidr_block        = cidrsubnet(aws_vpc.app.cidr_block, 8, count.index + 10)
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags              = { Name = "${local.name}-public-${count.index}" }
}

resource "aws_internet_gateway" "app" {
  vpc_id = aws_vpc.app.id
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.app.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.app.id
  }
}

resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_security_group" "balancer" {
  name        = "${local.name}-balancer"
  description = "Load balancer"
  vpc_id      = aws_vpc.app.id
}

resource "aws_security_group" "chat" {
  name        = "${local.name}-chat"
  description = "Chat task"
  vpc_id      = aws_vpc.app.id
}

resource "aws_security_group" "api" {
  name        = "${local.name}-api"
  description = "API task"
  vpc_id      = aws_vpc.app.id
}

resource "aws_vpc_security_group_ingress_rule" "cloudfront_to_balancer" {
  security_group_id = aws_security_group.balancer.id
  description       = "CloudFront only"
  prefix_list_id    = data.aws_ec2_managed_prefix_list.cloudfront.id
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_ingress_rule" "chat_to_balancer" {
  security_group_id            = aws_security_group.balancer.id
  description                  = "Only the chat may call the API"
  referenced_security_group_id = aws_security_group.chat.id
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
}

locals {
  tasks = {
    chat = { group = aws_security_group.chat.id, port = 8501 }
    api  = { group = aws_security_group.api.id, port = 8000 }
  }
}

resource "aws_vpc_security_group_egress_rule" "balancer_to_task" {
  for_each                     = local.tasks
  security_group_id            = aws_security_group.balancer.id
  description                  = "To the ${each.key} task"
  referenced_security_group_id = each.value.group
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
}

resource "aws_vpc_security_group_ingress_rule" "task_from_balancer" {
  for_each                     = local.tasks
  security_group_id            = each.value.group
  description                  = "Load balancer only"
  referenced_security_group_id = aws_security_group.balancer.id
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
}

resource "aws_vpc_security_group_egress_rule" "task_to_aws" {
  for_each          = local.tasks
  security_group_id = each.value.group
  description       = "HTTPS to AWS"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

resource "aws_vpc_security_group_egress_rule" "chat_to_api" {
  security_group_id            = aws_security_group.chat.id
  description                  = "To the API"
  referenced_security_group_id = aws_security_group.balancer.id
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
}
