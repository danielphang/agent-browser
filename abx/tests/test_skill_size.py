"""#462: skills/browser/SKILL.md keeps what an agent needs on every task in at most 2,200 words. The rest lives in
skills/browser/references/, and SKILL.md names each file there, so an agent can reach every one of them."""
import re
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2] / "skills" / "browser"
SKILL = SKILL_DIR / "SKILL.md"


def test_skill_md_has_at_most_2200_words():
    assert len(SKILL.read_text().split()) <= 2200


def test_skill_md_names_every_reference_file_and_each_named_file_exists():
    named = set(re.findall(r"references/[\w.-]+\.md", SKILL.read_text()))
    present = {f"references/{p.name}" for p in (SKILL_DIR / "references").glob("*.md")}
    assert named == present
