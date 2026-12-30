"""Legislation.gov.uk XHTML → GFM transformer tests."""

import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from lib.transformer_legislation import LegislationTransformer


FIXTURES = Path(__file__).parent / "fixtures"


class LegislationTransformerTests(unittest.TestCase):
    def test_transforms_synthetic_article(self):
        source = (FIXTURES / "synthetic_legislation_article.xhtml").read_text(
            encoding="utf-8"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(
            source,
            citation="UK GDPR Article 9",
        )

        # Heading carries the citation.
        self.assertIn("# UK GDPR Article 9", markdown)
        # Title text.
        self.assertIn("Processing of special categories of personal data", markdown)
        # Numbered paragraphs.
        self.assertIn("1. Processing of personal data revealing", markdown)
        self.assertIn(
            "2. Paragraph 1 shall not apply", markdown
        )
        # Sub-paragraph (a) and (h).
        self.assertIn("(a) the data subject has given explicit consent.", markdown)
        self.assertIn(
            "(h) processing is necessary for the purposes of preventive", markdown
        )

    def test_real_uk_gdpr_article_009_extraction(self):
        path = FIXTURES / "uk_gdpr_article_009.xhtml"
        if not path.exists():
            self.skipTest("real fixture not captured")
        source = path.read_text(encoding="utf-8")
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="UK GDPR Article 9")

        self.assertIn("# UK GDPR Article 9", markdown)
        self.assertIn("special categories", markdown.lower())
        self.assertIn("racial or ethnic origin", markdown)
        self.assertIn("explicit consent", markdown)

    def test_keeps_cross_headings_that_scope_subsections(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h6 class="LegP2GroupTitle">All services</h6>'
            '<p class="LegClearFix LegP2Container">'
            '<span class="LegDS LegLHS LegP2No">(2)</span>'
            '<span class="LegDS LegRHS LegP2Text">A duty for every service.</span></p>'
            '<h6 class="LegP2GroupTitle">Additional duties for Category 1 services</h6>'
            '<p class="LegClearFix LegP2Container">'
            '<span class="LegDS LegLHS LegP2No">(4)</span>'
            '<span class="LegDS LegRHS LegP2Text">A duty for Category 1 only.</span></p>'
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="OSA 2023 s. 22")

        self.assertIn(
            "**All services**\n\n(2) A duty for every service.\n\n"
            "**Additional duties for Category 1 services**\n\n(4) A duty for Category 1 only.",
            markdown,
        )

    def test_keeps_eu_text_paragraphs_and_numbered_division_headings(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h5 class="LegClearFix LegDivision"><span class="LegDivisionNo">3.3.</span>'
            '<span class="LegDivisionTitle">Rule 12'
            '<span class="LegExtentRestriction" title="Applies to ">U.K.</span></span></h5>'
            '<p class="LegText">All other active devices are in Class I.</p>'
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Annex IX")

        self.assertIn("**3.3. Rule 12**\n\nAll other active devices are in Class I.", markdown)

    def test_renders_a_table_whole_as_markdown_at_its_place(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegText">Before the table.</p>'
            '<div class="LegTabular"><table class="LegTable"><thead><tr>'
            '<th><p class="LegText">Status</p></th><th><p class="LegText">Questioner</p></th>'
            '</tr></thead><tbody><tr>'
            '<td class="LegTD">A person with Part 4A permission.</td>'
            '<td class="LegTD"><p class="LegText">The FCA.</p></td>'
            "</tr></tbody></table></div>"
            '<p class="LegText">After the table.</p>'
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn(
            "Before the table.\n\n"
            "| Status | Questioner |\n"
            "| --- | --- |\n"
            "| A person with Part 4A permission. | The FCA. |\n\n"
            "After the table.",
            markdown,
        )
        self.assertEqual(markdown.count("The FCA."), 1)

    def test_table_spans_keep_each_row_complete(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table class="LegTable"><thead><tr>'
            '<th colspan="2">Status</th><th>Questioner</th>'
            "</tr></thead><tbody>"
            '<tr><td>1</td><td>(a) A holder.</td><td rowspan="2">The FCA.</td></tr>'
            "<tr><td></td><td>(b) An associate.</td></tr>"
            '<tr><td>2</td><td colspan="2">A manager.</td></tr>'
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn(
            "| Status | Questioner |\n"
            "| --- | --- |\n"
            "| 1 (a) A holder. | The FCA. |\n"
            "| (b) An associate. | The FCA. |\n"
            "| 2 A manager. |  |",
            markdown,
        )

    def test_table_without_a_header_row_gets_an_empty_one(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody><tr><td>Part 3</td><td>Schedule 2 | 3</td></tr></tbody></table>"
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 20")

        self.assertIn("|  |  |\n| --- | --- |\n| Part 3 | Schedule 2 \\| 3 |", markdown)

    def test_table_cell_keeps_its_paragraphs_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th>Entry</th></tr></thead><tbody><tr><td>"
            '<p class="LegText">First words.</p><p class="LegText">Second words.</p>'
            "</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| First words.<br>Second words. |", markdown)

    def test_table_with_no_text_emits_nothing(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegText">Only words.</p>'
            "<table><tbody><tr><td> </td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertNotIn("|", markdown)
        self.assertIn("Only words.", markdown)

    def test_keeps_link_text_held_in_a_child_span(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegText">The Order 1997 (<a class="LegCitation" href="#">'
            "<span>S.I. 1997/1180</span></a>) applies.</p></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 17")

        self.assertIn("The Order 1997 (S.I. 1997/1180) applies.", markdown)

    def test_table_cell_keeps_loose_text_beside_its_paragraphs(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th>Entry</th></tr></thead><tbody><tr><td>"
            "Lead words <p>first.</p><p>second.</p> closing words"
            "</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| Lead words<br>first.<br>second.<br>closing words |", markdown)

    def test_table_orders_groups_and_ends_a_row_span_at_its_group(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><caption>Table 1</caption>"
            "<tfoot><tr><td>Note</td><td>Footer.</td></tr></tfoot>"
            "<thead><tr><th>No</th><th>Entry</th></tr></thead>"
            '<tbody><tr><td>1</td><td rowspan="3">Spans.</td></tr></tbody>'
            "</table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn(
            "**Table 1**\n\n"
            "| No | Entry |\n"
            "| --- | --- |\n"
            "| 1 | Spans. |\n"
            "| Note | Footer. |",
            markdown,
        )

    def test_header_is_the_first_row_when_it_is_all_th(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody><tr><th>Part</th><th>Schedule</th></tr>"
            "<tr><td>Part 3</td><td>Schedule 2</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 20")

        self.assertIn("| Part | Schedule |\n| --- | --- |\n| Part 3 | Schedule 2 |", markdown)

    def test_nested_table_rows_stay_in_their_cell(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th>Outer</th></tr></thead><tbody><tr><td>"
            "<table><tbody><tr><td>Inner.</td></tr></tbody></table>"
            "</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| Outer |\n| --- |\n| Inner. |", markdown)
        self.assertEqual(markdown.count("Inner."), 1)

    def test_column_span_is_capped(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><tbody><tr><td colspan="100000">Wide.</td></tr></tbody></table></div>'
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertEqual(markdown.splitlines()[-1].count("|"), 101)

    def test_real_roa_exceptions_order_article_003_keeps_each_questioner(self):
        source = (FIXTURES / "roa_exceptions_order_1975_article_003.xhtml").read_text(
            encoding="utf-8"
        )
        markdown = LegislationTransformer().transform(source, citation="ROA art. 3")

        self.assertIn("| Status | Questioner |\n| --- | --- |", markdown)
        self.assertIn(
            "| 1 A person with Part 4A permission. | The FCA, the PRA or the Bank of England. |",
            markdown,
        )
        questioner = "in relation to the person mentioned in sub-paragraph (a) of the first column. |"
        lines = markdown.splitlines()
        entry_2a = next(i for i, line in enumerate(lines) if line.startswith("| 2 (a) A person"))
        self.assertTrue(lines[entry_2a].endswith(questioner))
        self.assertTrue(lines[entry_2a + 1].startswith("| (b) An associate"))
        self.assertTrue(lines[entry_2a + 1].endswith(questioner))

    def test_real_uk_gdpr_article_017_keeps_its_table_and_citation(self):
        source = (FIXTURES / "uk_gdpr_article_017.xhtml").read_text(encoding="utf-8")
        markdown = LegislationTransformer().transform(source, citation="UK GDPR Art. 17")

        # Paragraph 4(a) names the offence "column 1" and the data subject
        # "column 2", so the unheaded entry-number column folds into Offence.
        self.assertIn("| Offence | Data subject |", markdown)
        self.assertNotIn("|  | Offence |", markdown)
        row_10 = next(line for line in markdown.splitlines() if line.startswith("| 10. "))
        self.assertIn("(S.I. 1997/1180 (N.I. 9)) (harassment offences: Northern Ireland)", row_10)
        self.assertEqual(row_10.count(" | "), 1)
        self.assertTrue(row_10.endswith("| The person against whom the offence is committed |"))
        self.assertLess(
            markdown.index("The table is as follows"), markdown.index("| Offence |")
        )

    def test_unheaded_entry_number_column_folds_into_the_next(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th></th><th>Offence</th><th>Person</th></tr></thead><tbody>"
            "<tr><th>1.</th><td>First offence.</td><td>First person.</td></tr>"
            "<tr><th>2A</th><td>Second offence.</td><td>Second person.</td></tr>"
            "<tr><td></td><td>Third offence.</td><td>Third person.</td></tr>"
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn(
            "| Offence | Person |\n| --- | --- |\n"
            "| 1. First offence. | First person. |\n"
            "| 2A Second offence. | Second person. |\n"
            "| Third offence. | Third person. |",
            markdown,
        )

    def test_unheaded_column_of_words_stays_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th></th><th>Rate</th></tr></thead><tbody>"
            "<tr><th>1.</th><td>5%</td></tr>"
            "<tr><th>Standard band</th><td>20%</td></tr>"
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn("|  | Rate |\n| --- | --- |\n| 1. | 5% |\n| Standard band | 20% |", markdown)

    def test_unheaded_column_of_short_words_stays_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th></th><th>Rate</th></tr></thead><tbody>"
            "<tr><th>low</th><td>5%</td></tr>"
            "<tr><th>high</th><td>20%</td></tr>"
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn("|  | Rate |\n| --- | --- |\n| low | 5% |\n| high | 20% |", markdown)

    def test_bracketed_letters_and_numbers_count_as_entry_numbers(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th></th><th>Person</th></tr></thead><tbody>"
            "<tr><th>(a)</th><td>First.</td></tr>"
            "<tr><th>(iv)</th><td>Second.</td></tr>"
            "<tr><th>(2)</th><td>Third.</td></tr>"
            "<tr><th>4)</th><td>Fourth.</td></tr>"
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn(
            "| Person |\n| --- |\n| (a) First. |\n| (iv) Second. |\n| (2) Third. |\n| 4) Fourth. |",
            markdown,
        )

    def test_unheaded_column_of_bracketed_words_or_years_stays_apart(self):
        for first, second in (("(low)", "(high)"), ("2025", "2026"), ("(civil)", "(i)")):
            with self.subTest(first=first):
                source = (
                    '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
                    "<table><thead><tr><th></th><th>Rate</th></tr></thead><tbody>"
                    f"<tr><th>{first}</th><td>5%</td></tr>"
                    f"<tr><th>{second}</th><td>20%</td></tr>"
                    "</tbody></table></div>"
                )
                markdown = LegislationTransformer().transform(source, citation="Art. 1")

                self.assertIn(f"|  | Rate |\n| --- | --- |\n| {first} | 5% |", markdown)

    def test_spaced_bracketed_label_counts_as_an_entry_number(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th></th><th>Person</th></tr></thead><tbody>"
            "<tr><th>( a )</th><td>First.</td></tr>"
            "<tr><th>(b)</th><td>Second.</td></tr>"
            "<tr><th>(aa)</th><td>Third.</td></tr>"
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn("| Person |\n| --- |\n| ( a ) First. |\n| (b) Second. |\n| (aa) Third. |", markdown)

    def test_inserted_and_long_entry_numbers_fold(self):
        for labels in (("(i)", "(ia)", "(ii)"), ("(b)", "(ba)", "(za)"), ("(iii)", "(iiia)", "(xiv)"), ("(xl)", "(xli)", "(lxxx)"), ("(aa)", "(aaa)", "(bbb)"), ("(za)", "(zza)", "(zaa)", "(a)"), ("999.", "1000.", "1001.")):
            with self.subTest(labels=labels):
                rows = "".join(f"<tr><th>{label}</th><td>Entry {i}.</td></tr>" for i, label in enumerate(labels))
                source = (
                    '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
                    f"<table><thead><tr><th></th><th>Person</th></tr></thead><tbody>{rows}</tbody></table></div>"
                )
                markdown = LegislationTransformer().transform(source, citation="Art. 1")

                self.assertIn(f"| Person |\n| --- |\n| {labels[0]} Entry 0. |", markdown)

    def test_unheaded_column_needs_a_named_column_beside_it(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th></th><th></th></tr></thead><tbody>"
            "<tr><td>1.</td><td>Only entry.</td></tr>"
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn("| 1. | Only entry. |", markdown)

    def test_table_keeps_untagged_prose_around_it(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<p>Rule that governs the table.</p>"
            "<table><thead><tr><th>Entry</th></tr></thead><tbody><tr><td>One.</td></tr></tbody></table>"
            "<p>Closing rule.</p></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn(
            "Rule that governs the table.\n\n| Entry |\n| --- |\n| One. |\n\nClosing rule.",
            markdown,
        )
        self.assertNotIn("repealed", markdown)

    def test_row_span_reaches_past_an_empty_column(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody>"
            '<tr><td>1</td><td>(a)</td><td rowspan="2">The FCA.</td></tr>'
            "<tr><td>2</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn("| 2 |  | The FCA. |", markdown)

    def test_row_span_zero_reaches_the_end_of_its_group(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody>"
            '<tr><td rowspan="0">The FCA.</td><td>(a)</td></tr>'
            "<tr><td>(b)</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn("| The FCA. | (a) |\n| The FCA. | (b) |", markdown)

    def test_table_in_a_numbered_container_is_not_flattened_into_prose(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<div class="LegP2Container"><span class="LegP2No">(13)</span><span>Lead-in words.</span>'
            "<table><thead><tr><th>Part</th></tr></thead><tbody><tr><td>Part 3</td></tr></tbody></table>"
            "</div></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 20")

        self.assertIn("(13) Lead-in words.", markdown)
        self.assertEqual(markdown.count("Part 3"), 1)
        self.assertIn("| Part 3 |", markdown)

    def test_table_with_only_a_caption_keeps_it(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><caption>Table 1</caption><tbody><tr><td></td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("**Table 1**", markdown)
        self.assertNotIn("repealed", markdown)

    def test_nested_table_cells_stay_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th>Outer</th></tr></thead><tbody><tr><td>"
            "<table><tbody><tr><td>FCA</td><td>PRA</td></tr><tr><td>Bank of England</td></tr></tbody></table>"
            "</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| FCA<br>PRA<br>Bank of England |", markdown)

    def test_overlapping_spans_finish(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><tbody><tr><td>A</td><td rowspan="2">B</td></tr>'
            '<tr><td colspan="3">C</td></tr></tbody></table></div>'
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| A | B |  |\n| C |  |  |", markdown)

    def test_row_span_is_capped_at_its_group(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><tbody><tr><td rowspan="100000">Tall.</td></tr></tbody></table></div>'
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertEqual(markdown.count("Tall."), 1)

    def test_rows_directly_under_the_table_keep_document_order(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody><tr><td>First.</td></tr></tbody>"
            "<tr><td>Second.</td></tr></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| First. |\n| Second. |", markdown)

    def test_container_never_takes_a_cell_as_its_text(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<div class="LegP2Container"><span class="LegP2No">(13)</span><span>Lead-in words.</span>'
            "<table><thead><tr><th>Part</th></tr></thead><tbody><tr><td>"
            '<p class="LegP2Text">Cell words.</p></td></tr></tbody></table>'
            "</div></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 20")

        self.assertIn("(13) Lead-in words.\n\n| Part |\n| --- |\n| Cell words. |", markdown)
        self.assertEqual(markdown.count("Cell words."), 1)

    def test_table_in_a_container_follows_the_container_line(self):
        """No legislation.gov.uk source in the manifest nests a table in a
        numbered container; if one does, the container's prose comes first
        and the table follows it whole, never read as the container's text."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<div class="LegP2Container"><span class="LegP2No">(13)</span><span>Lead-in words.</span>'
            "<table><thead><tr><th>Part</th></tr></thead><tbody><tr><td>Part 3</td></tr></tbody></table>"
            "</div></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 20")

        self.assertIn("(13) Lead-in words.\n\n| Part |\n| --- |\n| Part 3 |", markdown)
        self.assertEqual(markdown.count("Part 3"), 1)

    def test_container_never_takes_a_cell_as_its_fragment_number(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<div class="LegSP2Container"><p class="LegSP2Text">Opening words.</p>'
            "<table><thead><tr><th>No</th></tr></thead><tbody><tr><td>"
            '<span class="LegSN1No">7</span></td></tr></tbody></table></div></div>'
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("\nOpening words.\n", markdown)
        self.assertEqual(markdown.count("7"), 1)

    def test_displaced_row_span_does_not_return(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><tbody><tr><td>A</td><td rowspan="3">B</td></tr>'
            '<tr><td colspan="2">C</td></tr><tr><td>D</td></tr></tbody></table></div>'
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| A | B |\n| C |  |\n| D |  |", markdown)
        self.assertEqual(markdown.count("B"), 1)

    def test_zero_row_span_with_very_many_digits(self):
        zeros = "0" * 5000
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            f'<table><tbody><tr><td rowspan="{zeros}">Held.</td><td>1</td></tr>'
            "<tr><td>2</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| Held. | 2 |", markdown)

    def test_fallback_keeps_headings_in_document_order(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<p>First rule.</p>"
            "<table><thead><tr><th>Entry</th></tr></thead><tbody><tr><td>One.</td></tr></tbody></table>"
            '<p class="LegP2GroupTitle">Later heading</p>'
            "<p>Second rule.</p></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertLess(markdown.index("First rule."), markdown.index("| Entry |"))
        self.assertLess(markdown.index("| One. |"), markdown.index("**Later heading**"))
        self.assertLess(markdown.index("**Later heading**"), markdown.index("Second rule."))
        self.assertEqual(markdown.count("Later heading"), 1)

    def test_zero_row_span_reads_any_spelling_and_keeps_the_cap(self):
        rows = "".join(f"<tr><td>{n}</td></tr>" for n in range(2, 103))
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><tbody><tr><td rowspan="00">Held.</td><td>1</td></tr>'
            f"{rows}</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertEqual(markdown.count("Held."), 100)
        self.assertIn("| Held. | 2 |", markdown)

    def test_caption_only_table_with_empty_rows_is_just_the_caption(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><caption>Table 1</caption><tr></tr><tr><td></td></tr></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("**Table 1**", markdown)
        self.assertNotIn("|", markdown)

    def test_cell_line_break_keeps_words_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th>Entry</th></tr></thead><tbody><tr><td>First<br/>Second</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| First<br>Second |", markdown)

    def test_paragraph_heading_alone_is_not_a_repeal(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP2GroupTitle">Later heading</p>'
            "<table><tbody><tr><td> </td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn("**Later heading**", markdown)
        self.assertNotIn("repealed", markdown)

    def test_dot_only_paragraph_heading_still_reads_as_repealed(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP2GroupTitle"><span class="LegRepealed">. . . . . .</span></p>'
            "<table><tbody><tr><td> </td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn("_Provision repealed. See source for amendment history._", markdown)

    def test_table_only_nested_containers_keep_prose_and_one_table(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<p>Before words.</p>"
            '<div class="LegP2Container"><div class="LegP3Container">'
            "<table><thead><tr><th>Entry</th></tr></thead><tbody><tr><td>Table entry.</td></tr></tbody></table>"
            "</div></div><p>After words.</p></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertEqual(markdown.count("Table entry."), 1)
        self.assertLess(markdown.index("Before words."), markdown.index("| Table entry. |"))
        self.assertLess(markdown.index("| Table entry. |"), markdown.index("After words."))

    def test_empty_thead_does_not_take_a_data_row_as_header(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead></thead><tbody><tr><td>Only row.</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("|  |\n| --- |\n| Only row. |", markdown)

    def test_cell_escapes_literal_angle_brackets_and_ampersands(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead><tr><th>Entry</th></tr></thead><tbody><tr><td>"
            "See &lt;annex-a&gt; &amp; notes<br/>Next</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Sch. 1")

        self.assertIn("| See &lt;annex-a&gt; &amp; notes<br>Next |", markdown)

    def test_tables_outside_the_snippet_are_left_out(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml">'
            '<div class="LegSnippet"><p class="LegText">Provision words.</p>'
            "<table><thead><tr><th>Law</th></tr></thead><tbody><tr><td>Inside.</td></tr></tbody></table></div>"
            "<table><tbody><tr><td>Page furniture.</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 1")

        self.assertIn("| Inside. |", markdown)
        self.assertNotIn("Page furniture.", markdown)

    def test_columns_under_one_spanning_heading_fold_together(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th colspan="2">Status</th><th>Questioner</th></tr></thead>'
            "<tbody><tr><td>2</td><td>(a) A holder.</td><td>The FCA.</td></tr>"
            "<tr><td></td><td>(b) An associate.</td><td>The PRA.</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn(
            "| Status | Questioner |\n| --- | --- |\n"
            "| 2 (a) A holder. | The FCA. |\n| (b) An associate. | The PRA. |",
            markdown,
        )

    def test_columns_stay_apart_under_a_second_thead_row(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead>"
            '<tr><td>Item</td><td colspan="2">Rate</td></tr>'
            "<tr><td></td><td>Reduced</td><td>Standard</td></tr></thead>"
            "<tbody><tr><td>(1)</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("|  | Reduced | Standard |\n| (1) | 10 | 20 |", markdown)

    def test_columns_stay_apart_under_a_later_heading_cell(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody>"
            '<tr><th>Item</th><th colspan="2">Rate</th></tr>'
            '<tr><td></td><th scope="col">Reduced</th><th scope="col">Standard</th></tr>'
            "<tr><td>(1)</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("|  | Reduced | Standard |\n| (1) | 10 | 20 |", markdown)

    def test_columns_stay_apart_under_sub_headings_after_a_data_row(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody>"
            '<tr><th>Item</th><th colspan="2">Rate</th></tr>'
            "<tr><td>Note</td><td></td><td></td></tr>"
            '<tr><td></td><th scope="col">Reduced</th><th scope="col">Standard</th></tr>'
            "<tr><td>(1)</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("|  | Reduced | Standard |\n| (1) | 10 | 20 |", markdown)

    def test_a_row_label_heading_still_folds_its_group(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th colspan="2">Status</th><th>Questioner</th></tr></thead>'
            '<tbody><tr><th scope="col">1</th><td>A holder.</td><td>The FCA.</td></tr></tbody>'
            "</table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn("| Status | Questioner |\n| --- | --- |\n| 1 A holder. | The FCA. |", markdown)

    def test_sub_heading_carried_by_a_row_span_keeps_columns_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody>"
            '<tr><th>Item</th><th colspan="2">Rate</th></tr>'
            '<tr><td></td><th rowspan="2">Reduced</th><td></td></tr>'
            "<tr><td></td><th>Standard</th></tr>"
            "<tr><td>(1)</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("| (1) | 10 | 20 |", markdown)

    def test_one_group_folds_while_another_keeps_its_sub_headings(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><tbody>"
            '<tr><th colspan="2">Status</th><th colspan="2">Rate</th></tr>'
            "<tr><td></td><td></td><th>Reduced</th><th>Standard</th></tr>"
            "<tr><td>1</td><td>A holder.</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("| Status | Rate |  |\n| --- | --- | --- |", markdown)
        self.assertIn("| 1 A holder. | 10 | 20 |", markdown)

    def test_row_scoped_labels_in_different_cells_still_fold(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th colspan="3">Status</th><th>Questioner</th></tr></thead><tbody>'
            '<tr><th scope="row">2</th><td></td><td>A holder.</td><td>The FCA.</td></tr>'
            '<tr><td></td><th scope="row">(a)</th><td>An associate.</td><td>The PRA.</td></tr>'
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn(
            "| Status | Questioner |\n| --- | --- |\n"
            "| 2 A holder. | The FCA. |\n| (a) An associate. | The PRA. |",
            markdown,
        )

    def test_group_without_sub_headings_folds_beside_one_with_them(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<table><thead>"
            '<tr><th colspan="2" rowspan="2">Status</th><th colspan="2">Rate</th></tr>'
            "<tr><th>Reduced</th><th>Standard</th></tr></thead>"
            "<tbody><tr><td>1</td><td>A holder.</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("| Status | Rate |  |\n| --- | --- | --- |", markdown)
        self.assertIn("| 1 A holder. | 10 | 20 |", markdown)

    def test_row_group_labels_in_different_cells_still_fold(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th colspan="2">Status</th><th>Questioner</th></tr></thead><tbody>'
            '<tr><th scope="rowgroup">2</th><td>A holder.</td><td>The FCA.</td></tr>'
            '<tr><td></td><th scope="rowgroup">(a)</th><td>The PRA.</td></tr>'
            "</tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Art. 3")

        self.assertIn("| Status | Questioner |\n| --- | --- |", markdown)

    def test_row_scoped_labels_in_a_thead_row_do_not_split(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th colspan="2">Status</th><th>Rate</th></tr>'
            '<tr><th scope="rowgroup">Entries</th><th scope="row">Description</th><th></th></tr></thead>'
            "<tbody><tr><td>1</td><td>A holder.</td><td>10</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("| 1 A holder. | 10 |", markdown)

    def test_empty_thead_cells_do_not_split(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th colspan="2">Status</th><th>Rate</th></tr>'
            "<tr><th></th><th></th><th></th></tr></thead>"
            "<tbody><tr><td>1</td><td>A holder.</td><td>10</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("| Status | Rate |", markdown)
        self.assertIn("| 1 A holder. | 10 |", markdown)

    def test_one_thead_sub_heading_keeps_its_group_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th>Item</th><th colspan="2">Rate</th></tr>'
            '<tr><td></td><th scope="col">Reduced</th><td></td></tr></thead>'
            "<tbody><tr><td>1</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("| 1 | 10 | 20 |", markdown)

    def test_thead_sub_heading_spanning_into_a_group_keeps_it_apart(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<table><thead><tr><th>Item</th><th colspan="2">Rate</th></tr>'
            '<tr><th colspan="2">Standard</th><th></th></tr></thead>'
            "<tbody><tr><td>1</td><td>10</td><td>20</td></tr></tbody></table></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 24")

        self.assertIn("| 1 | 10 | 20 |", markdown)

    def test_container_keeps_closing_words_beside_its_table(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<div class="LegP2Container"><span class="LegP2No">(13)</span><span>Lead-in words.</span>'
            "<table><thead><tr><th>Part</th></tr></thead><tbody><tr><td>Part 3</td></tr></tbody></table>"
            "<span>Closing words.</span></div></div>"
        )
        markdown = LegislationTransformer().transform(source, citation="s. 20")

        self.assertEqual(markdown.count("Closing words."), 1)
        self.assertEqual(markdown.count("Part 3"), 1)

    def test_real_equality_act_section_020_keeps_its_table(self):
        source = (FIXTURES / "equality_act_2010_section_020.xhtml").read_text(encoding="utf-8")
        markdown = LegislationTransformer().transform(source, citation="EqA 2010 s. 20")

        self.assertIn(
            "| Part of this Act | Applicable Schedule |\n"
            "| --- | --- |\n"
            "| Part 3 (services and public functions) | Schedule 2 |",
            markdown,
        )
        self.assertIn("| Each of the Parts mentioned above | Schedule 21 |", markdown)
        self.assertLess(
            markdown.index("(13) The applicable Schedule is"),
            markdown.index("| Part of this Act |"),
        )

    def test_real_osa_section_022_scopes_category_1_duties(self):
        source = (FIXTURES / "osa_2023_section_022.xhtml").read_text(encoding="utf-8")
        markdown = LegislationTransformer().transform(source, citation="OSA 2023 s. 22")

        all_services = markdown.index("**All services**")
        category_1 = markdown.index("**Additional duties for Category 1 services**")
        self.assertLess(all_services, markdown.index("(2) When deciding on, and implementing"))
        self.assertLess(markdown.index("(3) When deciding on"), category_1)
        self.assertLess(category_1, markdown.index("(4) A duty—"))

    def test_real_osa_schedule_003_keeps_title_parts_and_group_headings(self):
        source = (FIXTURES / "osa_2023_schedule_003.xhtml").read_text(encoding="utf-8")
        markdown = LegislationTransformer().transform(source, citation="OSA 2023 Sch. 3")

        self.assertIn("_Timing of providers’ assessments_", markdown)
        part_1 = markdown.index(
            "**PART 1 - Timing of illegal content risk assessments and children’s access assessments**"
        )
        group = markdown.index(
            "**Part 3 services already in operation at the outset of the regime provided for by this Act**"
        )
        part_3 = markdown.index("**PART 3 - Pre-existing Part 4B services**")
        self.assertLess(part_1, group)
        self.assertLess(group, markdown.index("1(1) This paragraph applies"))
        self.assertLess(part_3, markdown.index("\n7"))
        self.assertNotIn("U.K.", markdown)

    def test_collapses_repealed_dot_only_paragraphs_into_marker(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h5 class="LegClearFix LegP1ContainerFirst">'
            '<span class="LegDS LegP1No">14</span>'
            '<span class="LegDS LegP1GroupTitleFirst">Automated decision-making</span>'
            "</h5>"
            '<p class="LegRHS LegP1Text">. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .</p>'
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="DPA 2018 s. 14")

        self.assertIn("# DPA 2018 s. 14", markdown)
        self.assertIn("_Provision repealed.", markdown)
        # Run of dots must NOT appear in the output.
        self.assertNotIn(". . . . . . . . . .", markdown)

    def test_collapses_repealed_dot_only_numbered_paragraphs(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h5><span class="LegDS LegP1No">21</span><span class="LegDS LegP1GroupTitleFirst">Definitions</span></h5>'
            '<p class="LegClearFix LegP2Container"><span class="LegDS LegLHS LegP2No">(1)</span><span class="LegDS LegRHS LegP2Text">. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .</span></p>'
            '<p class="LegClearFix LegP2Container"><span class="LegDS LegLHS LegP2No">(2)</span><span class="LegDS LegRHS LegP2Text">. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .</span></p>'
            '<p class="LegClearFix LegP2Container"><span class="LegDS LegLHS LegP2No">(3)</span><span class="LegDS LegRHS LegP2Text">Active text here.</span></p>'
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="DPA 2018 s. 21")

        self.assertNotIn(". . . . . . . . . .", markdown)
        self.assertIn("(1) _(repealed)_", markdown)
        self.assertIn("(2) _(repealed)_", markdown)
        self.assertIn("(3) Active text here.", markdown)

    def test_strips_change_delimiters_but_keeps_additions(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            "<h3><span class=\"LegP1No\">Section 1</span></h3>"
            "<p>Original text <span class=\"LegChangeDelimiter\">[</span>"
            "<span class=\"LegAddition\">added later</span>"
            "<span class=\"LegChangeDelimiter\">]</span>"
            " continued.</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="Test Section 1")

        self.assertIn("added later", markdown)
        self.assertNotIn("[", markdown)
        self.assertNotIn("]", markdown)

    def test_keeps_closing_words_that_follow_a_sub_paragraph_list(self):
        """The operative limb of a provision often sits after its (a)/(b) list,
        in a bare LegP2Text outside any container. Dropping it silently removes
        the duty the provision imposes, leaving a body that reads complete."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegClearFix LegP2Container">'
            '<span class="LegDS LegLHS LegP2No">1.</span>'
            '<span class="LegDS LegP2Text LegRHS">Where a decision is-</span>'
            "</p>"
            '<p class="LegClearFix LegP3Container">'
            '<span class="LegDS LegLHS LegP3No">(a)</span>'
            '<span class="LegDS LegP3Text LegRHS">based on personal data, and</span>'
            "</p>"
            '<p class="LegClearFix LegP3Container">'
            '<span class="LegDS LegLHS LegP3No">(b)</span>'
            '<span class="LegDS LegP3Text LegRHS">solely automated,</span>'
            "</p>"
            '<p class="LegP2Text LegRHS">the controller must ensure safeguards '
            "are in place.</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="Test Article 22C")

        self.assertIn("the controller must ensure safeguards are in place.", markdown)

    def test_keeps_block_text_that_introduces_a_list(self):
        """A block of text after a note can open a list with a bare LegLevel{n}
        paragraph ("Here "Act" means-"). Dropping it leaves the list with no
        words that say what it defines."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP2ParaText">In this Group "state-regulated" means '
            "registered under a public general Act.</p>"
            '<div class="LegBlockText">'
            '<p class="LegLevel3"><span class="LegAddition">Here "Act" means-</span></p>'
            '<div class="LegAlphaList"><div class="LegListItem">'
            '<div class="LegLevel4No LegListItemNo">(a)</div>'
            '<p class="LegListTextStandard LegLevel4">an Act of Parliament;</p>'
            "</div></div>"
            "</div>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="Test Sch. 9 Group 7")

        self.assertIn('Here "Act" means-', markdown)
        self.assertLess(markdown.index('Here "Act" means-'), markdown.index("an Act of Parliament;"))

    def test_keeps_the_number_of_a_paragraph_that_holds_only_sub_paragraphs(self):
        # Conduct Regulations 2003 reg. 8(2): paragraph (a) has no words of its
        # own, only limbs (i) and (ii), so its text span holds a lone space.
        src = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP2ParaText">(2) Paragraph (1) shall not apply where\u2014</p>'
            '<p class="LegClearFix LegP3Container">'
            '<span class="LegDS LegLHS LegP3No">(a)</span>'
            '<span class="LegDS LegRHS LegP3Text">\u2003</span></p>'
            '<p class="LegClearFix LegP4Container">'
            '<span class="LegDS LegLHS LegP4No">(i)</span>'
            '<span class="LegDS LegRHS LegP4Text">a fee is permitted; and</span></p>'
            '<p class="LegClearFix LegP3Container">'
            '<span class="LegDS LegLHS LegP3No">(b)</span>'
            '<span class="LegDS LegRHS LegP3Text">the parties are connected.</span></p>'
            '</div>'
        )

        markdown = LegislationTransformer().transform(src, citation="Example reg. 8")

        lines = [line.strip() for line in markdown.splitlines() if line.strip()]
        self.assertEqual(
            ["(a)", "(i) a fee is permitted; and", "(b) the parties are connected."],
            lines[-3:],
        )

    def test_fallback_emits_a_number_only_paragraph_once(self):
        # The limb is untagged, so the fallback adds every <p> itself. A <p>
        # container's number must not come from both routes, and a <div>
        # container's number, which the fallback does not see, must not go.
        for tag in ("p", "div"):
            with self.subTest(tag=tag):
                src = (
                    '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
                    f'<{tag} class="LegClearFix LegP3Container">'
                    '<span class="LegDS LegLHS LegP3No">(a)</span>'
                    f'<span class="LegDS LegRHS LegP3Text">\u2003</span></{tag}>'
                    '<p>(i) Untagged limb.</p>'
                    '</div>'
                )

                markdown = LegislationTransformer().transform(src, citation="Example reg. 8")

                lines = [line.strip() for line in markdown.splitlines() if line.strip()]
                self.assertEqual(["(a)", "(i) Untagged limb."], lines[-2:])
                self.assertEqual(1, lines.count("(a)"))

    def test_closing_words_are_not_duplicated_into_their_container(self):
        """Closing words are emitted once, in source order, and a provision
        whose text sits inside a container is not emitted twice."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegClearFix LegP2Container">'
            '<span class="LegDS LegLHS LegP2No">1.</span>'
            '<span class="LegDS LegP2Text LegRHS">Only text.</span>'
            "</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="Test Article 1")

        self.assertEqual(1, markdown.count("Only text."))

    def test_fallback_ignores_page_furniture_outside_the_snippet(self):
        """Documents whose provision text carries none of the LegP*Container
        classes fall back to emitting bare paragraphs. legislation.gov.uk wraps
        the provision in LegSnippet and the surrounding page in sibling markup,
        so the fallback must stay inside the snippet or it emits licence and
        navigation furniture as though it were statute."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml">'
            '<div class="LegSnippet">'
            '<p class="LegP1ParaText">5. The amendments do not apply to any '
            "decision taken before 5th February 2026.</p>"
            "</div>"
            "<p>All content is available under the Open Government Licence "
            "v3.0 except where otherwise stated.</p>"
            "<p>Back to top</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="S.I. 2026/82 regulation 5")

        self.assertIn("decision taken before 5th February 2026.", markdown)
        self.assertNotIn("Open Government Licence", markdown)
        self.assertNotIn("Back to top", markdown)

    def test_transforms_leg_sp_schedule_paragraph_classes(self):
        """Some schedules (e.g. Equality Act 2010 Sch. 2) typeset their
        numbered paragraphs under LegSP*Container/No/Text rather than the
        LegP* family every section uses. Without recognising both, only a
        stray LegP-classed amendment quotation survives extraction and the
        rest of the schedule silently disappears."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegClearFix LegSP2Container">'
            '<span class="LegDS LegLHS LegSP2No">(1)</span>'
            '<span class="LegDS LegSP2Text LegRHS">A must comply with the first requirement.</span>'
            "</p>"
            '<p class="LegClearFix LegSP3Container">'
            '<span class="LegDS LegLHS LegSP3No">(a)</span>'
            '<span class="LegDS LegSP3Text LegRHS">to avoid the disadvantage.</span>'
            "</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="Equality Act 2010 Sch. 2")

        self.assertIn("(1) A must comply with the first requirement.", markdown)
        self.assertIn("(a) to avoid the disadvantage.", markdown)

    def test_transforms_flat_para_text_paragraphs(self):
        """Statutory instruments (MLR 2017, PECR, the FPO and RAO) typeset
        each numbered paragraph as a flat LegP{n}ParaText <p> carrying its
        own "(1)" rather than as a LegP{n}Container. The first one also
        opens with the provision number ("4.—(1) ..."). Without this, every
        lead paragraph of every regulation vanished and only the (a)/(b)
        sub-paragraph lists survived."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h3 class="LegP1GroupTitleFirst">Meaning of business relationship</h3>'
            '<p class="LegP1ParaText">'
            '<span class="LegP1No" id="regulation-4">4.</span>'
            "\u2014(1) For the purpose of these Regulations, \u201c"
            '<span class="LegTerm">business relationship</span>'
            "\u201d means a relationship which\u2014</p>"
            '<p class="LegClearFix LegP3Container">'
            '<span class="LegDS LegLHS LegP3No">(a)</span>'
            '<span class="LegDS LegRHS LegP3Text">arises out of the business of the relevant person, and</span>'
            "</p>"
            '<p class="LegP2ParaText">(2) An estate agent is to be treated as entering into a business relationship with a purchaser.</p>'
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="MLR 2017 reg. 4")

        self.assertIn(
            "(1) For the purpose of these Regulations, \u201cbusiness relationship\u201d "
            "means a relationship which\u2014",
            markdown,
        )
        self.assertNotIn("4.\u2014", markdown)
        self.assertIn("(a) arises out of the business of the relevant person, and", markdown)
        self.assertIn("(2) An estate agent is to be treated", markdown)
        self.assertLess(markdown.index("(1) For the purpose"), markdown.index("(a) arises"))
        self.assertLess(markdown.index("(a) arises"), markdown.index("(2) An estate agent"))

    def test_labels_each_concurrent_extent_version(self):
        """Some provisions (MDR 2002 reg. 2, Police Act 1997 s. 113A) have a
        separate version for each territorial extent, served back to back in
        one snippet. Without a label the second version reads as a duplicate
        of the first."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h3 class="LegP1GroupTitleFirst"> Interpretation'
            '<span class="LegConcurrent"><span class="LegExtentRestriction" '
            'title="Applies to England, Wales and Scotland">E+W+S</span></span></h3>'
            '<p class="LegP1ParaText"><span class="LegP1No">2.</span>'
            "—(1) In these Regulations the GB terms apply.</p>"
            '<h3 class="LegP1GroupTitleFirst"> Interpretation'
            '<span class="LegConcurrent"><span class="LegExtentRestriction" '
            'title="Applies to Northern Ireland">N.I.</span></span></h3>'
            '<p class="LegP1ParaText"><span class="LegP1No">2.</span>'
            "—(1) In these Regulations the NI terms apply.</p>"
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="MDR 2002 reg. 2")

        self.assertEqual(1, markdown.count("_Interpretation_"))
        gb_label = markdown.index("**Extent:** England, Wales and Scotland\n")
        gb_text = markdown.index("(1) In these Regulations the GB terms apply.")
        ni_label = markdown.index("**Extent:** Northern Ireland\n")
        ni_text = markdown.index("(1) In these Regulations the NI terms apply.")
        self.assertLess(gb_label, gb_text)
        self.assertLess(gb_text, ni_label)
        self.assertLess(ni_label, ni_text)

    def test_single_extent_version_carries_no_label(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h3 class="LegP1GroupTitleFirst"> Interpretation'
            '<span class="LegConcurrent"><span class="LegExtentRestriction" '
            'title="Applies to England and Wales">E+W</span></span></h3>'
            '<p class="LegP1ParaText"><span class="LegP1No">2.</span>'
            "—(1) In these Regulations the terms apply.</p>"
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Test")

        self.assertNotIn("**Extent:**", markdown)

    def test_single_paragraph_para_text_drops_only_the_provision_number(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP1ParaText">'
            '<span class="LegP1No">7.</span>'
            "  The following are supervisory authorities\u2014</p>"
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="MLR 2017 reg. 7")

        self.assertIn("\nThe following are supervisory authorities\u2014\n", markdown)
        self.assertNotIn("7.", markdown.split("\n", 1)[1])

    def test_para_text_without_a_number_span_keeps_a_leading_dash(self):
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP1ParaText">\u2014 subject to paragraph (2).</p>'
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Test")

        self.assertIn("\n\u2014 subject to paragraph (2).\n", markdown)

    def test_keeps_block_amendment_text(self):
        """Conduct Regulations reg. 32(2) and (3) quote the inserted and
        substituted words in LegP2TextAmend and LegTextAmend paragraphs,
        which used to be dropped, leaving "insert—" with nothing after it."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP2ParaText">(2) In regulation 5(1) after'
            " “upon the work-seeker” insert—</p>"
            '<p class="LegP2TextAmend"><span class="LegAmendingText">'
            '<span class="LegAmendQuote">“</span>, or the person supplied'
            '<span class="LegAmendQuote">”</span></span>.</p>'
            '<p class="LegP2ParaText">(3) For regulation 6(1), substitute the'
            " following:</p>"
            '<p class="LegTextAmend"><span class="LegAmendingText">'
            '<span class="LegAmendQuote">“</span>An employment business may'
            " not subject to any detriment— </span></p>"
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="Test")

        self.assertIn(
            "insert—\n\n“, or the person supplied”.\n", markdown
        )
        self.assertIn(
            "following:\n\n“An employment business may not subject to any"
            " detriment—\n",
            markdown,
        )

    def test_transforms_level_five_containers(self):
        """RAO 2001 art. 61(3)(a)(iii)(aa) nests five deep; the fifth level
        used to be dropped silently."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegClearFix LegP4Container">'
            '<span class="LegDS LegLHS LegP4No">(iii)</span>'
            '<span class="LegDS LegRHS LegP4Text">at least 40% of that land is used\u2014</span>'
            "</p>"
            '<p class="LegClearFix LegP5Container">'
            '<span class="LegDS LegLHS LegP5No">(aa)</span>'
            '<span class="LegDS LegRHS LegP5Text">as or in connection with a dwelling; or</span>'
            "</p>"
            "</div>"
        )
        markdown = LegislationTransformer().transform(source, citation="RAO 2001 art. 61")

        self.assertIn("(iii) at least 40% of that land is used\u2014", markdown)
        self.assertIn("(aa) as or in connection with a dwelling; or", markdown)

    def test_transforms_top_level_schedule_paragraph_number(self):
        """A schedule paragraph with no sub-items (e.g. Equality Act 2010
        Sch. 2 para. 1) carries its own number and text directly on a
        LegSP1Container leaf -- there is no LegP2Container etc. beneath it
        at all. `LegP1Container` at this same level means a section heading
        (handled once by `_find_title`), so the two must not be conflated:
        emitting this paragraph's number+text must not also duplicate or
        suppress the document title."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<h3><span class="LegDS LegP1No">2</span>'
            '<span class="LegDS LegP1GroupTitleFirst">The duty</span></h3>'
            '<p class="LegClearFix LegSP1Container">'
            '<span class="LegDS LegP1No">1</span>'
            '<span class="LegDS LegRHS LegP1Text">'
            "This Schedule applies where a duty to make reasonable "
            "adjustments is imposed on A by this Part.</span>"
            "</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="Equality Act 2010 Sch. 2")

        self.assertIn("_The duty_", markdown)
        self.assertIn(
            "1 This Schedule applies where a duty to make reasonable "
            "adjustments is imposed on A by this Part.",
            markdown,
        )
        self.assertEqual(1, markdown.count("The duty"))

    def test_falls_back_to_leg_sn_numbers_on_a_paragraph_fragment(self):
        """A schedule paragraph fetched at paragraph granularity (e.g.
        .../schedule/1/paragraph/18/data.xht) has no ancestor to carry its
        own number, so legislation.gov.uk folds it into sibling LegSN1No
        (the paragraph number), LegSN2No (the first sub-item number), ...
        spans on the same LegSP2Container leaf instead of a LegP2No/
        LegSP2No this transformer otherwise looks for."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegClearFix LegSP2Container">'
            '<span class="LegDS LegSN1No">18</span>'
            '<span class="LegDS LegSN2No">(1)</span>'
            '<span class="LegDS LegRHS LegP2Text">This condition is met if&#8212;</span>'
            "</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="DPA 2018 Sch. 1 para. 18")

        self.assertIn("18(1) This condition is met if—", markdown)

    def test_leg_sn_fallback_concatenates_more_than_two_levels(self):
        """The fallback is not hard-coded to paragraph+sub-item -- it walks
        LegSN1No, LegSN2No, LegSN3No, ... until one is missing, so a
        fragment nested three deep still carries its full number."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegClearFix LegSP2Container">'
            '<span class="LegDS LegSN1No">18</span>'
            '<span class="LegDS LegSN2No">(1)</span>'
            '<span class="LegDS LegSN3No">(a)</span>'
            '<span class="LegDS LegRHS LegP2Text">the processing is necessary.</span>'
            "</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="DPA 2018 Sch. 1 para. 18")

        self.assertIn("18(1)(a) the processing is necessary.", markdown)

    def test_leg_sn_fallback_stops_at_an_empty_span(self):
        """An empty LegSN{n}No span (no text) must stop the walk rather
        than being appended as a blank segment, and must not probe deeper
        levels past it -- a gap in the middle is not a gap to skip over."""
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegClearFix LegSP2Container">'
            '<span class="LegDS LegSN1No">18</span>'
            '<span class="LegDS LegSN2No"></span>'
            '<span class="LegDS LegSN3No">(a)</span>'
            '<span class="LegDS LegRHS LegP2Text">the processing is necessary.</span>'
            "</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="DPA 2018 Sch. 1 para. 18")

        self.assertIn("18 the processing is necessary.", markdown)
        self.assertNotIn("(a)", markdown)

    def test_leg_sn_fallback_is_bounded(self):
        """A malformed or adversarial document cannot spin the LegSN walk
        forever -- it stops at _MAX_SCHEDULE_FRAGMENT_DEPTH levels even if
        every level up to and past it is actually present."""
        max_depth = LegislationTransformer._MAX_SCHEDULE_FRAGMENT_DEPTH
        spans = "".join(
            f'<span class="LegDS LegSN{n}No">{n}</span>' for n in range(1, max_depth + 3)
        )
        source = (
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            f'<p class="LegClearFix LegSP2Container">{spans}'
            '<span class="LegDS LegRHS LegP2Text">text.</span>'
            "</p>"
            "</div>"
        )
        transformer = LegislationTransformer()
        markdown = transformer.transform(source, citation="Test")

        expected_number = "".join(str(n) for n in range(1, max_depth + 1))
        self.assertIn(f"{expected_number} text.", markdown)
        self.assertNotIn(str(max_depth + 1), markdown)


class ContainedElementsTests(unittest.TestCase):
    """`_contained_elements` decides which text is already covered by a
    container walk. Get it wrong in one direction and closing words vanish; in
    the other, every provision is emitted twice."""

    SOURCE = (
        '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
        '<p class="LegClearFix LegP2Container">'
        '<span class="LegDS LegP2Text LegRHS">Inside a container.</span>'
        "</p>"
        '<p class="LegP2Text LegRHS">Outside every container.</p>'
        "</div>"
    )

    def setUp(self):
        self.root = ET.fromstring(self.SOURCE)
        self.contained = LegislationTransformer()._contained_elements(self.root)

    def _find(self, text):
        for element in self.root.iter():
            if (element.text or "").strip() == text:
                return element
        raise AssertionError(f"no element with text {text!r}")

    def test_span_within_a_container_is_contained(self):
        self.assertIn(id(self._find("Inside a container.")), self.contained)

    def test_container_itself_is_contained(self):
        container = self._find("Inside a container.")
        parent = next(e for e in self.root.iter() if container in list(e))

        self.assertIn(id(parent), self.contained)

    def test_paragraph_outside_every_container_is_not_contained(self):
        self.assertNotIn(id(self._find("Outside every container.")), self.contained)

    def test_root_without_containers_yields_nothing_contained(self):
        root = ET.fromstring(
            '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
            '<p class="LegP1ParaText">Sole paragraph.</p>'
            "</div>"
        )

        self.assertEqual(set(), LegislationTransformer()._contained_elements(root))


class TabbedDefinitionListTests(unittest.TestCase):
    """A `LegTabbedDef` list carries the interpretation subsection's defined
    terms. Before the fix its items rendered as nothing, so a subsection that
    reads "In this Chapter—" was followed by an empty line (DMCC 2024 s. 225(3))."""

    SOURCE = (
        '<div xmlns="http://www.w3.org/1999/xhtml" class="LegSnippet">'
        '<p class="LegClearFix LegP2Container">'
        '<span class="LegDS LegLHS LegP2No">(3)</span>'
        '<span class="LegDS LegRHS LegP2Text">In this Chapter\u2014</span>'
        "</p>"
        '<ul class="LegTabbedDef LegUnorderedList">'
        "<li>"
        '<p class="LegListTextStandard LegLevel3">'
        '\u201c<span class="LegTerm">commercial practice</span>\u201d means an act or '
        "omission by a trader relating to the promotion or supply of\u2014"
        "</p>"
        "<div>"
        '<div class="LegAlphaList">'
        '<div class="LegListItem">'
        '<div class="LegLevel4No LegListItemNo">(a)</div>'
        '<p class="LegListTextStandard LegLevel4">'
        "the trader\u2019s product to a consumer,"
        "</p>"
        "</div>"
        "</div>"
        "</div>"
        "</li>"
        "<li>"
        '<p class="LegListTextStandard LegLevel3">'
        '\u201c<span class="LegTerm">consumer</span>\u201d means an individual acting '
        "for purposes that are wholly or mainly outside the individual\u2019s business;"
        "</p>"
        "</li>"
        "</ul>"
        "</div>"
    )

    def setUp(self):
        self.markdown = LegislationTransformer().transform(
            self.SOURCE, citation="DMCC 2024 s. 225"
        )

    def test_defined_terms_survive_extraction(self):
        self.assertIn(
            "\u201ccommercial practice\u201d means an act or omission by a trader",
            self.markdown,
        )
        self.assertIn(
            "\u201cconsumer\u201d means an individual acting for purposes", self.markdown
        )

    def test_lettered_items_within_a_definition_keep_their_number(self):
        self.assertIn("(a) the trader\u2019s product to a consumer,", self.markdown)

    def test_definitions_follow_the_subsection_that_introduces_them(self):
        lines = [line for line in self.markdown.splitlines() if line.strip()]
        introduction = next(
            index for index, line in enumerate(lines) if "In this Chapter" in line
        )

        self.assertIn("commercial practice", lines[introduction + 1])

if __name__ == "__main__":
    unittest.main()
