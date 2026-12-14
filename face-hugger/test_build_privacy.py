import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class BuildPrivacyTests(unittest.TestCase):
    def setUp(self):
        builder = Path(__file__).with_name('build-privacy.py').resolve()
        scratch = TemporaryDirectory(dir=builder.parent)
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name)
        self.builder = self.directory / builder.name
        shutil.copyfile(builder, self.builder)
        self.source = self.directory / 'privacy.md'
        self.output = self.directory / 'privacy.html'

    def build(self, markdown):
        self.source.write_text(markdown, encoding='utf-8')
        return subprocess.run(
            [sys.executable, str(self.builder), str(self.source)],
            cwd=self.directory,
            capture_output=True,
            text=True,
        )

    def test_renders_inline_markdown(self):
        result = self.build(
            '# *Face* _Hugger_ **privacy** & <notes>\n\n'
            '## _Local_ *data* and **support**\n\n'
            '*One* and _two_ use **strong & <safe>** text.\n'
            'The name file_name_here stays literal.\n\n'
            'See [*help* _page_ & **details** <here>](https://example.test/'
            'help_page?topic=_privacy_&mode="full").\n'
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text(encoding='utf-8')
        self.assertIn('<title>Face Hugger privacy &amp; &lt;notes&gt; · Bubstack</title>', html)
        self.assertIn('<h1><em>Face</em> <em>Hugger</em> <strong>privacy</strong> '
                      '&amp; &lt;notes&gt;</h1>', html)
        self.assertIn('<h2><em>Local</em> <em>data</em> and <strong>support</strong></h2>', html)
        self.assertIn('<p><em>One</em> and <em>two</em> use <strong>strong &amp; '
                      '&lt;safe&gt;</strong> text. The name file_name_here stays literal.</p>', html)
        self.assertIn('<a href="https://example.test/help_page?topic=_privacy_&amp;mode=&quot;full&quot;">'
                      '<em>help</em> <em>page</em> &amp; <strong>details</strong> &lt;here&gt;</a>', html)

    def test_preserves_link_destinations_inside_emphasis(self):
        result = self.build(
            '# _Read [policy](/help/_privacy_)_\n\n'
            '*See [help](/help/a*b)* and **[details](/help/a**b)**.\n'
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text(encoding='utf-8')
        self.assertIn('<title>Read policy · Bubstack</title>', html)
        self.assertIn('<h1><em>Read <a href="/help/_privacy_">policy</a></em></h1>', html)
        self.assertIn('<p><em>See <a href="/help/a*b">help</a></em> and '
                      '<strong><a href="/help/a**b">details</a></strong>.</p>', html)

    def test_escapes_link_destinations_once(self):
        result = self.build(
            '# Policy\n\n'
            'See [query](https://a.com/?a=1&b=2).\n\n'
            'See [quoted](https://a.com/?q="x").\n\n'
            'See [both](https://a.com/?a=1&b="2"&c=3).\n'
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text(encoding='utf-8')
        self.assertIn('<a href="https://a.com/?a=1&amp;b=2">query</a>', html)
        self.assertIn('<a href="https://a.com/?q=&quot;x&quot;">quoted</a>', html)
        self.assertIn('<a href="https://a.com/?a=1&amp;b=&quot;2&quot;&amp;c=3">both</a>', html)
        self.assertNotIn('&amp;amp;', html)
        self.assertNotIn('&amp;quot;', html)

    def test_preserves_quote_escaping_in_page_title_and_heading(self):
        result = self.build('# *Hugger\'s* _"policy"_\n\nBody text.\n')

        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text(encoding='utf-8')
        self.assertIn('<title>Hugger&#x27;s &quot;policy&quot; · Bubstack</title>', html)
        self.assertIn('<h1><em>Hugger&#x27;s</em> <em>&quot;policy&quot;</em></h1>', html)

    def test_rejects_unsupported_markdown_and_preserves_output(self):
        result = self.build('# Policy\n\nExisting privacy page.\n')
        self.assertEqual(result.returncode, 0, result.stderr)
        previous_output = self.output.read_bytes()
        examples = (
            ('- item', '- '),
            ('* item', '* '),
            ('  -\titem', '-\t'),
            ('12. item', '12. '),
            ('  1.\titem', '1.\t'),
            ('### Subheading', '###'),
            ('  #### Subheading', '####'),
            ('A `code` span', '`'),
            ('```', '`'),
        )
        for line, marker in examples:
            with self.subTest(line=line):
                self.output.write_bytes(previous_output)
                result = self.build(f'# Policy\n\nValid text.\n{line}\n')

                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stderr, f'{self.source}:4: unsupported Markdown syntax {marker!r}\n')
                self.assertEqual(self.output.read_bytes(), previous_output)

    def test_rejects_backticks_in_headings_before_creating_output(self):
        result = self.build('# Policy\n\n## Data in `files`\n- Later error\n')

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stderr, f"{self.source}:3: unsupported Markdown syntax '`'\n")
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
