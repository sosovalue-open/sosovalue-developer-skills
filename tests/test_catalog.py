"""验证发布目录、独立安装所需资源与双语入口，避免清单漂移。"""

import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
READMES = (ROOT / "README.md", ROOT / "README.zh-CN.md")
LINK = re.compile(r"\[[^\]\n]*\]\(([^()\s]+)\)")
SKILL_LINK = re.compile(r"\[`([a-z0-9-]+)`\]\(skills/\1/SKILL\.md\)")


def local_links(document):
    """忽略本仓库使用的围栏和行内代码示例，只检查实际的 Markdown 行内链接。"""
    text = document.read_text(encoding="utf-8")
    text = re.sub(r"^```[^\n]*\n.*?^```\s*$", "", text, flags=re.M | re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    for target in LINK.findall(text):
        url = urlsplit(target)
        if not url.scheme and not url.netloc and url.path:
            yield (document.parent / unquote(url.path)).resolve(), url.fragment


class CatalogTests(unittest.TestCase):
    def test_metadata_and_prompt(self):
        for folder in SKILLS.iterdir():
            if folder.name.startswith("."):
                continue
            with self.subTest(skill=folder.name):
                self.assertTrue(folder.is_dir() and not folder.is_symlink())
                text = (folder / "SKILL.md").read_text(encoding="utf-8")
                start, header, body = text.split("---\n", 2)
                self.assertFalse(start)
                self.assertTrue(body.strip())
                info = yaml.safe_load(header)
                self.assertEqual(info["name"], folder.name)
                self.assertRegex(folder.name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertLessEqual(len(folder.name), 64)
                self.assertTrue(1 <= len(info["description"].strip()) <= 1024)

                ui = yaml.safe_load((folder / "agents/openai.yaml").read_text(encoding="utf-8"))
                interface = ui["interface"]
                self.assertTrue(interface["display_name"].strip())
                self.assertTrue(25 <= len(interface["short_description"].strip()) <= 64)
                self.assertRegex(interface["default_prompt"], rf"\${folder.name}(?![a-z0-9-])")

    def test_sosovalue_api_is_instruction_only(self):
        """只读包只交付说明和界面文案，新增脚本、工具声明或符号链接需要重新审查。"""
        folder = SKILLS / "sosovalue-api"
        files = set()
        for entry in folder.rglob("*"):
            self.assertFalse(entry.is_symlink(), entry)
            if entry.is_dir():
                continue
            self.assertTrue(entry.is_file(), entry)
            self.assertFalse(entry.stat().st_mode & 0o111, entry)
            files.add(entry.relative_to(folder).as_posix())
        self.assertEqual(files, {"SKILL.md", "agents/openai.yaml"})

        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        header = yaml.safe_load(text.split("---\n", 2)[1])
        self.assertEqual(set(header), {"name", "description"})
        ui = yaml.safe_load((folder / "agents/openai.yaml").read_text(encoding="utf-8"))
        self.assertEqual(set(ui), {"interface"})
        self.assertEqual(
            set(ui["interface"]), {"display_name", "short_description", "default_prompt"}
        )

    def test_bilingual_catalog(self):
        skills = sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md"))
        self.assertTrue(skills)
        for doc in READMES:
            with self.subTest(document=doc.name):
                self.assertEqual(sorted(SKILL_LINK.findall(doc.read_text(encoding="utf-8"))), skills)

    def test_readme_language_switch(self):
        """两份 README 都能通过对应语言名称切换到另一份文档。"""
        english, chinese = READMES
        for source, label, target in [(english, "简体中文", chinese), (chinese, "English", english)]:
            with self.subTest(document=source.name):
                self.assertIn(f"[{label}]({target.name})", source.read_text(encoding="utf-8"))

    def test_local_links_and_line_ranges(self):
        docs = [*READMES, ROOT / "CONTRIBUTING.md", *SKILLS.rglob("*.md")]
        for doc in docs:
            boundary = SKILLS / doc.relative_to(SKILLS).parts[0] if SKILLS in doc.parents else ROOT
            for target, fragment in local_links(doc):
                with self.subTest(document=doc.name, target=target, fragment=fragment):
                    self.assertIn(boundary, target.parents)
                    self.assertTrue(target.exists())
                    if fragment.startswith("L"):
                        lines = re.fullmatch(r"L(\d+)(?:-L(\d+))?", fragment)
                        self.assertIsNotNone(lines)
                        start, end = int(lines[1]), int(lines[2] or lines[1])
                        self.assertTrue(1 <= start <= end <= len(target.read_bytes().splitlines()))
