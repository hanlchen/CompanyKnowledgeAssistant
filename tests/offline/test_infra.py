"""Rules for everything we create in AWS. They read the Terraform files, so they are free."""

import re
from pathlib import Path

import pytest
import yaml

INFRA = Path(__file__).parents[2] / "infra"
FILES = sorted(INFRA.rglob("*.tf"))
STACKS = ["base", "app"]


def code(stack: str) -> str:
    text = "\n".join(file.read_text() for file in sorted((INFRA / stack).glob("*.tf")))
    return re.sub(r"(^|\s)#.*", "", text)


def policy(name: str) -> str:
    """One policy document, up to the closing brace in the first column."""
    return re.search(
        rf'data "aws_iam_policy_document" "{name}" \{{\n(.*?)\n\}}', code("app"), re.DOTALL
    )[1]  # type: ignore[index]


def test_the_rules_look_at_something() -> None:
    assert len(FILES) > 15 and all('resource "aws_' in code(stack) for stack in STACKS)


@pytest.mark.parametrize("stack", STACKS)
def test_no_forbidden_service(stack: str) -> None:
    kinds = set(re.findall(r'resource "(\w+)"', code(stack)))
    assert not [k for k in kinds if re.search("nat_gateway|opensearch|elasticsearch|kendra", k)]
    assert "AWS::OpenSearch" not in code(stack)


@pytest.mark.parametrize("stack", STACKS)
def test_everything_is_tagged(stack: str) -> None:
    text = code(stack)
    assert text.count('provider "aws"') == 1  # A second one could leave out the tags.
    tags = re.search(r"default_tags \{\s*tags = \{(.*?)\}", text, re.DOTALL)
    assert tags and "project" in tags[1] and f'stack = "{stack}"' in tags[1]


@pytest.mark.parametrize("stack", STACKS)
def test_no_wildcard_rights(stack: str) -> None:
    text = code(stack)
    for actions in re.findall(r"\bactions\s*=\s*\[(.*?)\]", text, re.DOTALL):
        for action in re.findall(r'"([^"]+)"', actions):
            # The one exception is a rule that forbids everything without HTTPS.
            assert "*" not in action or (action == "s3:*" and 'effect    = "Deny"' in text), action
    assert "AdministratorAccess" not in text and "policy_arn" not in text
    everything = re.findall(r'actions\s*=\s*\[([^\]]*)\]\s*resources = \["\*"\]', text)
    assert all(actions == '"ecr:GetAuthorizationToken"' for actions in everything)


def test_the_api_can_only_do_its_job() -> None:
    allowed = set(re.findall(r'"([a-z0-9]+:[A-Z]\w+)"', policy("api")))
    assert allowed == {
        "bedrock:InvokeModel",
        "s3vectors:GetVectors",
        "s3vectors:QueryVectors",
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:Query",
        "dynamodb:UpdateItem",
    }
    settings = yaml.safe_load((INFRA.parent / "config" / "settings.yaml").read_text())
    models, place = settings["models"], settings["search"]
    assert models["answer"] in policy("api") and models["embedding"] in policy("api")
    assert models["judge"] not in code("app")
    assert f"bucket/{place['bucket']}/index/{place['index']}" in code("app")


def test_the_chat_can_do_nothing_in_aws() -> None:
    chat = re.search(r"\n    chat = \{\n(.*?)\n    \}\n", code("app").split("containers")[1], re.S)
    assert chat and re.search(r"role\s+= null", chat[1])


def test_only_cloudfront_and_the_chat_reach_the_load_balancer() -> None:
    text = code("app")
    assert re.search(r"internal\s+= true", text)
    rules = re.findall(
        r'resource "aws_vpc_security_group_ingress_rule" "(\w+)" \{(.*?)\n\}', text, re.S
    )
    assert {name for name, _ in rules} == {
        "cloudfront_to_balancer",
        "chat_to_balancer",
        "task_from_balancer",
    }
    assert not any("cidr" in body for _, body in rules)
