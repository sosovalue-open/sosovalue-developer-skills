"""验证发布目录、独立安装所需资源与双语入口，避免清单漂移。"""

import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
READMES = (ROOT / "README.md", ROOT / "README.zh-CN.md")
ETF = ROOT / "examples/etf-review"
TUTORIALS = tuple(ETF / doc.name for doc in READMES)
LINK = re.compile(r"\[[^\]\n]*\]\(([^()\s]+)\)")
SKILL_LINK = re.compile(r"\[`([a-z0-9-]+)`\]\(skills/\1/SKILL\.md\)")


def links(document):
    """忽略本仓库使用的围栏和行内代码示例，只检查实际的 Markdown 行内链接。"""
    text = document.read_text(encoding="utf-8")
    text = re.sub(r"^```[^\n]*\n.*?^```\s*$", "", text, flags=re.M | re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    return [urlsplit(target) for target in LINK.findall(text)]


def local_links(document):
    for url in links(document):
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
        """首页和案例页均能原地切换语言。"""
        for english, chinese in (READMES, TUTORIALS):
            for source, label, target in [(english, "简体中文", chinese), (chinese, "English", english)]:
                with self.subTest(document=source):
                    self.assertIn(f"[{label}]({target.name})", source.read_text(encoding="utf-8"))

    def test_etf_review_samples(self):
        """三份文件分别保留缺失、空结果和业务失败，避免布尔值被当成整数零。"""
        cases = [
            ("A", "missing-code.json", {"data": []}),
            ("B", "empty-data.json", {"code": 0, "data": []}),
            ("C", "business-error.json", {"code": 400001, "data": None}),
        ]
        for label, name, expected in cases:
            with self.subTest(sample=name):
                body = (ETF / name).read_text(encoding="utf-8").strip()
                response = json.loads(body)
                self.assertEqual(response, expected)
                if "code" in response:
                    self.assertIs(type(response["code"]), int)
                for tutorial in TUTORIALS:
                    text = tutorial.read_text(encoding="utf-8")
                    self.assertRegex(text, rf"(?m)^{label} +HTTP 200 +{re.escape(body)}$")
                    self.assertIn(f"]({name})", text)

    def test_first_review(self):
        """首个安装命令与内嵌样本匹配，单独安装即可试用。"""
        sample = (ETF / "missing-code.json").read_text(encoding="utf-8").strip()
        for home, tutorial in zip(READMES, TUTORIALS):
            with self.subTest(document=home):
                text = home.read_text(encoding="utf-8")
                installs = re.findall(r"^npx skills@[^\n]+ --skill (\S+) --agent codex$", text, re.M)
                self.assertEqual(installs[:1], ["sosovalue-api"])
                self.assertIn("go-review", installs)
                prompt = text.split("```text\n", 1)[1].split("```", 1)[0]
                self.assertTrue(prompt.startswith("$sosovalue-api "))
                self.assertIn(f"HTTP 200\n{sample}", prompt)
                self.assertIn((tutorial, ""), local_links(home))

    def test_etf_inflow_example(self):
        """净流出、显式零和字段缺失不能合并为同一种展示状态。"""
        for tutorial in TUTORIALS:
            with self.subTest(document=tutorial):
                text = tutorial.read_text(encoding="utf-8")
                sample = json.loads(text.split("```json", 1)[1].split("```", 1)[0])
                outflow, zero, unknown = sample["data"]
                self.assertEqual(outflow["total_net_inflow"], -1250000)
                self.assertIs(type(zero["total_net_inflow"]), int)
                self.assertEqual(zero["total_net_inflow"], 0)
                self.assertNotIn("total_net_inflow", unknown)

    def test_platform_links(self):
        """离线检查平台链接的语言、端点、参数和快速开始的定位。"""
        tags = "?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content="
        monitor = "https://github.com/sosovalue-open/sosovalue-api-examples/blob/main/market-monitor/"
        for lang, home, tutorial in zip(("en", "zh"), READMES, TUTORIALS):
            locale = "" if lang == "en" else "/zh"
            docs = f"https://sosovalue.com{locale}/developer/docs"
            etf = docs + "/reference/etf-summary-history"
            anchor = "connect-to-the-open-api" if lang == "en" else "接入开放平台"
            expected = {
                home: [f"{etf}{tags}readme_{lang}", f"{docs}/reference/v3-candles{tags}candle_result"],
                tutorial: [
                    f"{docs}{tags}sample_contract#response",
                    f"{etf}{tags}sample_etf",
                    f"{docs}{tags}sample_live#request",
                ],
            }
            for doc, targets in expected.items():
                with self.subTest(document=doc):
                    urls = [u.geturl() for u in links(doc)]
                    self.assertIn(f"{monitor}{doc.name}#{anchor}", urls)
                    actual = [u for u in urls if "/developer/docs" in u]
                    self.assertCountEqual(actual, targets)

    def test_local_links_and_line_ranges(self):
        docs = [*READMES, *TUTORIALS, ROOT / "CONTRIBUTING.md", *SKILLS.rglob("*.md")]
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
