"""Offline regression tests for the portable Org formatter."""

from contextlib import redirect_stderr
from io import StringIO
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = (Path(__file__).resolve().parents[1] / "skills" / "org-inline-code-spacing"
          / "scripts" / "orgfmt.py")


class OrgFormat(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def cli(self, expected, *args, data=b""):
        run = subprocess.run([sys.executable, SCRIPT, *args], cwd=self.root,
                             input=data, capture_output=True, timeout=10)
        self.assertEqual(run.returncode, expected, run.stderr)
        self.assertNotIn(b"Traceback", run.stderr)
        return run

    def test_only_explicit_fix_inserts_spaces(self):
        source = "看=花=，听~雨~。\r\n=one= =two=".encode()
        expected = "看 =花= ，听 ~雨~ 。\r\n=one= =two=".encode()
        check = self.cli(1, "-", data=source)
        self.assertEqual(check.stdout, b"")
        self.assertIn(b":1:2: missing-space-before", check.stderr)
        fixed = self.cli(0, "--fix", "-", data=source)
        self.assertEqual(fixed.stdout, expected)
        self.assertIn(b"remaining=0", fixed.stderr)
        self.assertEqual(self.cli(0, "--fix", "-", data=expected).stdout, expected)

    def test_markup_in_body_heading_and_list(self):
        source = ("*** 风*轻*云/淡/。\n  * 看_画_，赏+花+。\n"
                  "+ 读=词=，听~歌~!\n- (=a=),\n\t~红~\u3000=x=\xa0\n"
                  "=a=，=b=。\n*标题*\n* 星 *闪*\n+ 星 +闪+")
        expected = ("*** 风 *轻* 云 /淡/ 。\n  * 看 _画_ ，赏 +花+ 。\n"
                    "+ 读 =词= ，听 ~歌~ !\n- ( =a= ),\n\t ~红~ \u3000 =x= \xa0\n"
                    "=a= ， =b= 。\n*标题*\n* 星 *闪*\n+ 星 +闪+")
        run = self.cli(0, "--fix", "-", data=source.encode())
        self.assertEqual(run.stdout.decode(), expected)
        self.assertEqual(self.cli(0, "--fix", "-", data=run.stdout).stdout, run.stdout)

    def test_mixed_residuals_use_final_positions(self):
        source = ("甲=X=。= a = 乙 `内=容=中`\n**示例=甲=**\n"
                  "前**粗体**后\n= b= =c =\n前* d* /e / _ f _ +g + ~ h~")
        expected = source.replace("甲=X=。", "甲 =X= 。")
        result = self.cli(1, "--fix", "-", data=source.encode())
        self.assertEqual(result.stdout.decode(), expected)
        self.assertIn(b":1:8: inner-space", result.stderr)
        self.assertIn(b"markdown-backtick", result.stderr)
        self.assertEqual(result.stderr.count(b"markdown-bold"), 2)
        self.assertIn(b"remaining=11", result.stderr)
        self.assertEqual(self.cli(1, "--fix", "-", data=result.stdout).stdout, result.stdout)

    def test_protected_regions_are_opaque(self):
        source = ("\ufeff  #+bEgIn_SrC text\r\n*星*中=月=。\r\n#+end_example\n"
                  "**粗体** `片段`\n  #+END_SRC\n#+title: 甲=X=\n"
                  "  #+BEGIN_EXAMPLE\n= a =\n#+end_example\r\n"
                  "=a *b* `c` **d**= ~a=b+c/d~\n"
                  r"\=escaped\= \*word\* \`ticks\`" "\n"
                  "[[file:alpha/beta][甲=x=乙]] https://host/p/q?a=b&v=c\n"
                  "[[note][跨行\n甲*风*乙]] 后=字=。\n")
        expected = source.replace("后=字=。", "后 =字= 。")
        run = self.cli(0, "--fix", "-", data=source.encode())
        self.assertEqual(run.stdout.decode(), expected)

    def test_common_literals_do_not_pair_across_words(self):
        source = ("alpha_beta_gamma v_one v_two 3+5-1+2 a+b+c x=one y=two\n"
                  "alpha/beta/gamma ../one/two ~/docs/chapter/a.org\n"
                  "a = b + c - d 读=词=。\n"
                  "x=1 选=红=。 foo_bar /two/\n")
        expected = source.replace("读=词=。", "读 =词= 。").replace("选=红=。", "选 =红= 。")
        self.assertEqual(self.cli(0, "--fix", "-", data=source.encode()).stdout.decode(), expected)

    def test_uncertain_pairs_are_reported_and_never_rewritten(self):
        cases = ("x=y=z", "前=a=b=后", "甲*外/内/层*乙", "*a /b* c/", "前~未闭",
                 "甲=悬空 *词*", "*前[[a][b]]后*", "甲=词=~另~乙", "甲=词=abc",
                 "$甲+乙+丙$", r"\(甲=乙=丙\)", "[[断开=字=。", "a==b", "甲=1+2=3")
        for source in cases:
            with self.subTest(source=source):
                run = self.cli(1, "--fix", "-", data=source.encode())
                self.assertEqual(run.stdout.decode(), source)
                self.assertIn(b":1:", run.stderr)

    def test_batch_is_explicit_bounded_and_preserves_file_bytes_and_modes(self):
        paths = [self.root / name for name in ("a.org", "b.org", "other.org")]
        a, b, other = paths
        original = "\ufeff看=花=。\r\n=one= =two=\n听~雨~，".encode()
        for path in paths:
            path.write_bytes(original)
            path.chmod(0o640)
        b.write_bytes("甲=花=乙\r\n".encode() * 20)
        check = self.cli(1, a, b)
        self.assertEqual(a.read_bytes(), original)
        self.assertEqual(check.stdout, b"")
        self.assertIn(b"remaining=44", check.stderr)
        self.assertIn(b"a.org:1:2:", check.stderr)
        self.assertLessEqual(len(check.stderr.splitlines()), 11)
        self.assertNotIn("花".encode(), check.stderr)
        run = self.cli(0, "--fix", a, b)
        self.assertEqual(run.stdout, b"")
        self.assertEqual(len(run.stderr.splitlines()), 1)
        self.assertEqual(a.read_bytes(), "\ufeff看 =花= 。\r\n=one= =two=\n听 ~雨~ ，".encode())
        self.assertEqual(b.read_bytes(), "甲 =花= 乙\r\n".encode() * 20)
        self.assertEqual(stat.S_IMODE(a.stat().st_mode), 0o640)
        before = [(p.stat().st_ino, p.stat().st_mtime_ns) for p in paths]
        self.cli(0, a, b)
        self.assertIn(b"changed=0", self.cli(0, "--fix", a, b).stderr)
        self.assertEqual([(p.stat().st_ino, p.stat().st_mtime_ns) for p in paths], before)
        self.assertEqual(other.read_bytes(), original)

    def test_reject_invalid_input_and_unsafe_targets(self):
        source = "甲=花=乙".encode()
        path = self.root / "note.org"
        path.write_bytes(source)
        alias = self.root / "link.org"
        alias.symlink_to(path)
        parent = self.root / "dir"
        parent.symlink_to(self.root, target_is_directory=True)
        invalid = self.root / "bad.org"
        invalid.write_bytes(b"\xff")
        wrong = self.root / "other.md"
        wrong.write_bytes(source)
        directory = self.root / "folder.org"
        directory.mkdir()
        for args in [(), ("--f", path), (wrong,), ("--fix", "-", path),
                     ("--fix", alias), ("--fix", parent / path.name), ("--fix", "dir/note.org"),
                     ("--fix", invalid), ("--fix", directory), ("--fix", wrong)]:
            with self.subTest(args=args):
                run = self.cli(2, *args)
                self.assertNotIn(b"remaining=0", run.stderr)
                self.assertEqual(run.stdout, b"")
        self.assertTrue(alias.is_symlink())
        self.assertEqual(path.read_bytes(), source)
        self.assertEqual(wrong.read_bytes(), source)
        self.assertEqual(invalid.read_bytes(), b"\xff")
        self.assertEqual(self.cli(2, "--fix", "-", data=b"\xff").stdout, b"")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires a FIFO")
    def test_fifo_and_read_only_file(self):
        fifo = self.root / "pipe.org"
        os.mkfifo(fifo)
        self.cli(2, "--fix", fifo)
        readonly = self.root / "locked.org"
        readonly.write_text("看=花=。", encoding="utf-8")
        readonly.chmod(0o400)
        self.cli(1, readonly)
        self.cli(2, "--fix", readonly)
        self.assertEqual(readonly.read_bytes(), "看=花=。".encode())

    def test_refuse_race_or_failed_replacement(self):
        main = runpy.run_path(str(SCRIPT))["main"]
        path = self.root / "note.org"
        original = "甲=花=乙".encode()
        create = tempfile.NamedTemporaryFile

        def race(*args, **kwargs):
            path.chmod(0o640)
            return create(*args, **kwargs)

        for target, side_effect in [("tempfile.NamedTemporaryFile", race),
                                    ("os.replace", OSError("failed write")),
                                    ("os.replace", lambda src, dst: None)]:
            path.write_bytes(original)
            path.chmod(0o600)
            with self.subTest(target=target), patch(target, side_effect=side_effect), \
                    redirect_stderr(StringIO()) as err:
                self.assertEqual(main(["--fix", str(path)]), 2)
                self.assertNotIn("remaining=0", err.getvalue())
                self.assertEqual(path.read_bytes(), original)
                self.assertEqual(list(self.root.iterdir()), [path])

    def test_doubt_about_scope_cannot_expose_literal_content(self):
        cases = ("甲=前[[p][内=词=甲=字=乙]]", r"\=词=，甲=花=乙", "*外=中*内=词=后*",
                 "笔/绘/作品.org", "前/字/词/字/", "*列 *嵌套*项*", "甲+1+乙", "a = foo = b",
                 "甲=未闭 `甲=词=乙=字=后`", "甲=未闭 https://host/甲=词=乙=字=后",
                 "甲=片段=尾=未闭", "#+begin_src\n甲=花=乙")
        for source in cases:
            with self.subTest(source=source):
                run = self.cli(1, "--fix", "-", data=source.encode())
                self.assertEqual(run.stdout.decode(), source)

    def test_whole_code_literals_and_unrelated_residuals(self):
        source = ("=https://host/x= ~[[ref][甲=花=乙]]~ ~a=b+c~\n"
                  "颜色*红*。 ``甲=花=乙``\n字=文=。\n= 空格 =\n")
        expected = source.replace("颜色*红*。", "颜色 *红* 。").replace("字=文=。", "字 =文= 。")
        path = self.root / "mixed.org"
        path.write_bytes(source.encode())
        run = self.cli(1, "--fix", path)
        self.assertIn(b"remaining=2", run.stderr)
        self.assertEqual(path.read_bytes(), expected.encode())
        self.assertIn(b"changed=0", self.cli(1, "--fix", path).stderr)

    def test_scan_preserves_line_and_character_coordinates(self):
        scan = runpy.run_path(str(SCRIPT))["scan"]
        issues = scan("#+title: a\r\n甲=花=乙\n")
        self.assertEqual([(f.line, f.column, f.rule) for f in issues], [
            (2, 2, "missing-space-before"), (2, 4, "missing-space-after")])

    def test_ambiguous_infix_and_paths_do_not_hide_independent_repairs(self):
        for literal in ("允许读/写/执行", "甲+a+乙", "总价=数量*单价=合计", "笔/绘/作品.org",
                        "总价=数量×单价=合计", "速度=距离 ÷ 时间=结果", "甲=一＋二=乙",
                        "前/字/词/字/", "甲+1+乙", "计算：甲+乙+丙", "选项：/目录/资料"):
            with self.subTest(literal=literal):
                source = literal + " 与 甲=花=乙"
                run = self.cli(1, "--fix", "-", data=source.encode())
                self.assertEqual(run.stdout.decode(), literal + " 与 甲 =花= 乙")
                self.assertIn(b"remaining=1", run.stderr)
                self.assertEqual(self.cli(1, "--fix", "-", data=run.stdout).stdout, run.stdout)

    def assert_repairs(self, source, expected, status):
        path = self.root / "sample.org"
        path.write_bytes(source.encode())
        self.assertEqual(self.cli(1, path).stdout, b"")
        self.assertEqual(path.read_bytes(), source.encode())
        fixed = self.cli(status, "--fix", path)
        self.assertEqual(fixed.stdout, b"")
        self.assertEqual(path.read_bytes(), expected.encode())
        before = path.stat()
        again = self.cli(status, "--fix", path)
        self.assertIn(b"changed=0", again.stderr)
        self.assertEqual(path.read_bytes(), expected.encode())
        self.assertEqual((before.st_ino, before.st_mtime_ns),
                         (path.stat().st_ino, path.stat().st_mtime_ns))
        fragment = self.cli(status, "--fix", "-", data=source.encode())
        self.assertEqual(fragment.stdout, expected.encode())
        self.assertEqual(self.cli(status, "--fix", "-", data=fragment.stdout).stdout,
                         expected.encode())
        return fragment.stderr

    def test_hidden_path_segments_do_not_end_italics(self):
        source = ("/p/.ini\n目录：/notes/.drafts/part-2.org，见=图=。\n"
                  "查 /集/../卷/.index 与（/正文/）")
        expected = ("/p/.ini\n目录：/notes/.drafts/part-2.org，见 =图= 。\n"
                    "查 /集/../卷/.index 与（ /正文/ ）")
        self.assertEqual(self.assert_repairs(source, expected, 1).count(b"possible-path"), 3)

    def test_products_and_prose_emphasis(self):
        source = ("体积：深*宽*高，见=图=。\n件数*批次*单价（元）\n"
                  "底*2*高 与（*示意*）\n读*诗*赏/画/。")
        expected = ("体积：深*宽*高，见 =图= 。\n件数*批次*单价（元）\n"
                    "底*2*高 与（ *示意* ）\n读 *诗* 赏 /画/ 。")
        self.assertEqual(self.assert_repairs(source, expected, 1).count(b"possible-formula"), 3)

    def test_fixed_width_and_table_rules_are_not_prose(self):
        protected = ("\ufeff:\t样例=风=景\r\n   : 看*花*。\r\n"
                     "|--+----|\n\t|---+--+---+----|  \n  |---+--+---\n")
        self.assertEqual(self.cli(0, "-", data=protected.encode()).stdout, b"")
        source = protected + "  | 名 | 选=青=色 | +删+。 |\n:注：=蓝=。"
        expected = protected + "  | 名 | 选 =青= 色 | +删+ 。 |\n:注： =蓝= 。"
        self.assertIn(b"remaining=0", self.assert_repairs(source, expected, 0))
        broken = protected + "|---+---| ~例子= |"
        self.assertIn(b"unpaired-marker", self.assert_repairs(broken, broken, 1))

    def test_mixed_column_dividers_are_structural_only_on_rule_lines(self):
        rules = "|---+---|---|\r\n  |--|----+--|--+--|  \n"
        self.assertEqual(self.cli(0, "-", data=rules.encode()).stdout, b"")
        row = "| 读=诗=。 | 赏+花+。 |"
        fixed = "| 读 =诗= 。 | 赏 +花+ 。 |"
        self.assertIn(b"remaining=0", self.assert_repairs(rules + row, rules + fixed, 0))
        bad = rules + "|---+---| ~bad= |"
        self.assertIn(b"unpaired-marker", self.assert_repairs(bad, bad, 1))

    def test_assignment_literals_and_separate_pairs(self):
        literals = ("示例 =笔=墨，纸=竹= 再看=图=。\n"
                    "=列=甲; 行=乙; 页=丙=\n"
                    "参数：=key=春,mode=秋=，看~说明~。\n"
                    "=式=值= 后接（=词=）\n")
        separate = "=乙= =丙= 与 =丁=、=戊=。"
        expected = ("示例 =笔=墨，纸=竹= 再看 =图= 。\n"
                    "=列=甲; 行=乙; 页=丙=\n"
                    "参数：=key=春,mode=秋=，看 ~说明~ 。\n"
                    "=式=值= 后接（ =词= ）\n"
                    "=乙= =丙= 与 =丁= 、 =戊= 。")
        self.assertEqual(self.assert_repairs(literals + separate, expected, 1)
                         .count(b"ambiguous-pair"), 4)

    def test_assignment_boundaries_do_not_consume_other_literals(self):
        assignments = "=下限=-5,上限=2=\n=甲=“暖”，乙=“冷”=\n"
        link = "[[dest][页=壹=，图=贰=。]]"
        code = "~页=甲=，图=乙=。~"
        source = assignments + f"=左=边 {link} 及=右=。\n=另=一 {code}"
        expected = assignments + f"=左= 边 {link} 及 =右= 。\n=另= 一 {code}"
        self.assertIn(b"remaining=2", self.assert_repairs(source, expected, 1))

    def test_assignments_touching_prose_are_still_ambiguous(self):
        source = "记录=篇=春，卷=秋=，续=章=。\n首=色=蓝，纸=白=\n选=早=、=晚=。"
        expected = "记录=篇=春，卷=秋=，续 =章= 。\n首=色=蓝，纸=白=\n选 =早= 、 =晚= 。"
        self.assertEqual(self.assert_repairs(source, expected, 1).count(b"ambiguous-pair"), 2)
        cells = "| 看=雪=景 | 读=诗=。 |\n听=雨=声。选=歌=。"
        fixed = "| 看 =雪= 景 | 读 =诗= 。 |\n听 =雨= 声。选 =歌= 。"
        self.assertIn(b"remaining=0", self.assert_repairs(cells, fixed, 0))
        crossed = "看=未闭[[id][甲=雨=，乙=雪=。]]"
        self.assertIn(b"possible-overlap", self.assert_repairs(crossed, crossed, 1))

    def test_assignment_chains_keep_their_bytes_at_any_right_edge(self):
        literal = "=城=南，区=东="
        for prefix in ("记录 ", "记录"):
            with self.subTest(prefix=prefix):
                lines = [prefix + literal + tail for tail in ("", "。", "）", "”", "】", "后")]
                source = "\r\n".join(lines)
                self.assertEqual(self.assert_repairs(source, source, 1).count(b"ambiguous-pair"), 6)
        quoted = f"示例“{literal}”。\n【{literal}】\n请把=层=上;段=中;节=下=写入目录。"
        self.assertEqual(self.assert_repairs(quoted, quoted, 1).count(b"ambiguous-pair"), 3)

    def test_assignment_chains_leave_independent_pairs_repairable(self):
        literal = "=风=轻，云=淡="
        source = (f"示例“{literal}”，另看=图=。\n取=样=本【{literal}】再读=文=。\n"
                  f"| {literal}后 | 读=诗=句 |\n{literal}后。看=景=。\n{literal}后 =例=。")
        expected = (f"示例“{literal}”，另看 =图= 。\n取 =样= 本【{literal}】再读 =文= 。\n"
                    f"| {literal}后 | 读 =诗= 句 |\n{literal}后。看 =景= 。\n{literal}后 =例= 。")
        self.assertEqual(self.assert_repairs(source, expected, 1).count(b"ambiguous-pair"), 5)
        pairs = "选“=山=”，看【=海=】。\n| =云=、=雨= | 见=星=光 |"
        fixed = "选“ =山= ”，看【 =海= 】。\n| =云= 、 =雨= | 见 =星= 光 |"
        self.assertIn(b"remaining=0", self.assert_repairs(pairs, fixed, 0))

    def test_punctuation_inside_assignments_is_not_an_outer_boundary(self):
        literals = ("示例 =右括号=】，左括号=【= 。\n=闭=”，开=“=后\n"
                    "=字=甲，符=【=\n“=右=】，左=【=”，再看=图=。")
        expected = literals.replace("再看=图=。", "再看 =图= 。")
        self.assertEqual(self.assert_repairs(literals, expected, 1).count(b"ambiguous-pair"), 4)
        adjacent = "取=样=【=风=轻，云=淡=】再看=图=。"
        fixed = "取 =样= 【=风=轻，云=淡=】再看 =图= 。"
        self.assertIn(b"remaining=1", self.assert_repairs(adjacent, fixed, 1))

    def test_field_values_are_not_pair_boundaries(self):
        data = ("=左=（，右=）=\n=末=），首=（=\n=符号=，；样式=全角=\n"
                "示例 =区域=（北），站点=林= 。\n=key=(x),mode=fast=\n"
                "=初=甲，次=（乙），末=丙=\n=符号=。，样式=中文=\n"
                "=名=月，分隔符=，=\n=字段=（内容）=\n")
        diag = self.assert_repairs(data, data, 1)
        self.assertEqual(diag.count(b"ambiguous-pair"), 9)

    def test_field_detection_respects_other_spans_and_cells(self):
        data = ("读=诗=。$字，名=甲=乙=丙=丁$\n读=诗=。`字，名=甲=乙=丙=丁`\n"
                "| =省=（南） 区=海= | 读=诗=。 |\n取=样=。[[id][图，名=甲=乙=丙=丁]]\n"
                "=省=（东），区=湖=，读=诗=。\n读=诗=，听~歌~，看=画=。")
        expected = (data.replace("读=诗=", "读 =诗= ").replace("取=样=", "取 =样= ")
                    .replace("听~歌~，看=画=。", "听 ~歌~ ，看 =画= 。"))
        diag = self.assert_repairs(data, expected, 1)
        self.assertEqual(diag.count(b"ambiguous-pair"), 2)
        self.assertIn(b"possible-formula", diag)
        self.assertIn(b"markdown-backtick", diag)

    def test_later_value_cannot_undo_field_protection(self):
        values = ("甲 乙", "~示意~", "[[note]]", "$x$", "https://example.org/a?x=1")
        data = "\n".join("=省=（南），说明=" + x + "=" for x in values)
        self.assert_repairs(data, data, 1)

    def test_empty_fields_and_glued_continuations_are_ambiguous(self):
        ambiguous = ("=名=，分隔符=，=\n=简称=；样式=全角=\n=名= 月，符=，=\n"
                     "=甲=一，乙=二=后=尾=\n=甲=（北），乙=二=后=尾=\n"
                     "=首=，次=末=\n=代号=,mode=full=")
        self.assertEqual(self.assert_repairs(ambiguous, ambiguous, 1)
                         .count(b"ambiguous-pair"), 7)
        clear = "读=诗=、=词=。\n=花= =叶=\n| 看=画=。 | 赏=月=。 |"
        fixed = "读 =诗= 、 =词= 。\n=花= =叶=\n| 看 =画= 。 | 赏 =月= 。 |"
        self.assertIn(b"remaining=0", self.assert_repairs(clear, fixed, 0))

    def test_field_keys_after_unicode_spaces_are_still_ambiguous(self):
        lines = ["=色=（白），" + space + "样式=淡=" for space in ("\u3000", "\xa0", "\u2009")]
        lines.extend(["=乙=甲\u3000k.=图=", "=省=（甲）\xa0类=乙=", "=省=（甲）\u2028类=乙="])
        data = "\n".join(lines)
        self.assertEqual(self.assert_repairs(data, data, 1).count(b"ambiguous-pair"), len(lines))

    def test_vertical_whitespace_cannot_enable_assignment_writes(self):
        for space in ("\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
            with self.subTest(space=space):
                text = f"=省={space}类=乙=\r\n文=乙={space}甲 k.=图=。\n读=诗=。"
                expected = text.replace("读=诗=。", "读 =诗= 。")
                diag = self.assert_repairs(text, expected, 1)
                self.assertIn(b":1:1: ambiguous-pair", diag)
                self.assertIn(b":2:2: ambiguous-pair", diag)

    def test_formula_scope_and_currency(self):
        source = ("花了 $5 元，甲=花=乙\n$$甲=花=乙$$\n"
                  "\\[\n甲=花=乙\n\\] 甲=花=乙\n[[断开\n甲=花=乙")
        expected = ("花了 $5 元，甲 =花= 乙\n$$甲=花=乙$$\n"
                    "\\[\n甲=花=乙\n\\] 甲 =花= 乙\n[[断开\n甲=花=乙")
        run = self.cli(1, "--fix", "-", data=source.encode())
        self.assertEqual(run.stdout.decode(), expected)
        self.assertIn(b"unclosed-link", run.stderr)
        self.assertEqual(run.stderr.count(b"possible-formula"), 2)
        self.assertIn(b"remaining=3", run.stderr)

    def test_unicode_separators_are_not_physical_line_endings(self):
        scan = runpy.run_path(str(SCRIPT))["scan"]
        issues = scan("甲=花=\x0c乙=月=\u2028丙=风=\r丁=雪=")
        self.assertEqual([(f.line, f.column) for f in issues], [
            (1, 2), (1, 4), (1, 7), (1, 9), (1, 12), (2, 2)])

    def test_block_delimiters_win_over_pending_markup(self):
        source = "金额 $未知\n#+begin_example\n$ 甲=花=乙\n#+end_example\n甲=花=乙"
        expected = source[:-5] + "甲 =花= 乙"
        run = self.cli(1, "--fix", "-", data=source.encode())
        self.assertEqual(run.stdout.decode(), expected)
        self.assertIn(b"unclosed-formula", run.stderr)

    def test_currency_with_punctuation_is_not_a_formula_opener(self):
        for literal in ("价格 $5。\n", "花了 $5，", "$5 与 $6 ", "$4.50, "):
            with self.subTest(literal=literal):
                source = literal + "甲=花=乙"
                run = self.cli(0, "--fix", "-", data=source.encode())
                self.assertEqual(run.stdout.decode(), literal + "甲 =花= 乙")
        formula = "$5 + 甲=花=乙$".encode()
        self.assertEqual(self.cli(1, "--fix", "-", data=formula).stdout, formula)


if __name__ == "__main__":
    unittest.main()
