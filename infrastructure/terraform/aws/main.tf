data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "random_password" "k3s_token" {
  length  = 48
  special = false
}

resource "aws_vpc" "this" {
  cidr_block           = "10.60.0.0/16"
  enable_dns_hostnames = true
  tags = { Name = var.project_name }
}

resource "aws_internet_gateway" "this" {
  vpc_id = aws_vpc.this.id
  tags   = { Name = var.project_name }
}

resource "aws_subnet" "nodes" {
  count                   = 2
  vpc_id                  = aws_vpc.this.id
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  cidr_block              = cidrsubnet(aws_vpc.this.cidr_block, 8, count.index + 1)
  map_public_ip_on_launch = true
  tags = { Name = "${var.project_name}-${count.index + 1}" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.this.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.this.id
  }
}

resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.nodes[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_security_group" "k3s" {
  name_prefix = "${var.project_name}-"
  vpc_id      = aws_vpc.this.id

  ingress {
    description = "SSH from operator"
    protocol    = "tcp"
    from_port   = 22
    to_port     = 22
    cidr_blocks = [var.allowed_cidr]
  }
  ingress {
    description = "HTTP dashboard from operator"
    protocol    = "tcp"
    from_port   = 80
    to_port     = 80
    cidr_blocks = [var.allowed_cidr]
  }
  ingress {
    description = "HTTPS from operator"
    protocol    = "tcp"
    from_port   = 443
    to_port     = 443
    cidr_blocks = [var.allowed_cidr]
  }
  ingress {
    description = "Chaos dashboard from operator"
    protocol    = "tcp"
    from_port   = 30080
    to_port     = 30080
    cidr_blocks = [var.allowed_cidr]
  }
  ingress {
    description = "K3s internal traffic"
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    self        = true
  }
  egress {
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { Name = var.project_name }
}

resource "aws_instance" "server" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = var.key_name
  subnet_id              = aws_subnet.nodes[0].id
  vpc_security_group_ids = [aws_security_group.k3s.id]
  user_data = templatefile("${path.module}/server-cloud-init.yaml.tftpl", {
    token = random_password.k3s_token.result
  })
  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.root_volume_gib
    delete_on_termination = true
    encrypted             = true
  }
  metadata_options {
    http_tokens = "required"
  }
  tags = { Name = "${var.project_name}-server", Role = "k3s-server" }
}

resource "aws_instance" "worker" {
  depends_on = [aws_instance.server]
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = var.key_name
  subnet_id              = aws_subnet.nodes[1].id
  vpc_security_group_ids = [aws_security_group.k3s.id]
  user_data = templatefile("${path.module}/worker-cloud-init.yaml.tftpl", {
    token      = random_password.k3s_token.result
    server_url = "https://${aws_instance.server.private_ip}:6443"
  })
  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.root_volume_gib
    delete_on_termination = true
    encrypted             = true
  }
  metadata_options {
    http_tokens = "required"
  }
  tags = { Name = "${var.project_name}-worker", Role = "chaos-worker" }
}

