from datetime import date

from mailroom.issue import Issue, load_issue
from mailroom.subscribers import Subscriber, load_subscribers


def test_subscribers_load_as_subscriber_objects() -> None:
    subscribers = load_subscribers("data/subscribers.csv")
    first = subscribers[0]
    assert isinstance(first, Subscriber)
    assert first.first_name == "Ayesha"
    assert first.email == "ayesha.khan@example.com"
    assert first.joined_on == date(2026, 9, 14)


def test_issue_01_has_one_link() -> None:
    issue = load_issue("issues/issue-01.md")
    assert issue.links == ["https://kettlebird.example/steep-club"]


def test_issue_has_subject_preview_and_body() -> None:
    issue = load_issue("issues/issue-01.md")
    assert issue.subject == "The Steep Club opens Monday"
    assert issue.preview is not None and issue.preview.startswith("Your monthly tea box")
    assert issue.body.startswith("Hi {{first_name}},")


def test_personalize_fills_the_name_and_leaves_unsubscribe_alone() -> None:
    issue = load_issue("issues/issue-01.md")
    text = issue.personalize("Ayesha")
    assert "Hi Ayesha," in text
    assert "{{first_name}}" not in text
    assert "{{unsubscribe_url}}" in text


def test_issue_from_text_without_headers() -> None:
    issue = Issue.from_text("Hi {{first_name}},\n")
    assert issue.subject is None
    assert issue.preview is None
    assert issue.links == []
