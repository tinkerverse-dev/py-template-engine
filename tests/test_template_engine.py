"""Automated unit test suite for Jinja/Mustache-style Template Engine."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from template_engine.engine import Template, render_template
from template_engine.environment import register_filter


class TestTemplateEngine(unittest.TestCase):
    """Test suite covering Lexer, Parser, Expressions, Filters, Conditionals, and Loops."""

    def test_plain_text(self):
        tpl = Template("<h1>Static Page Content</h1>")
        self.assertEqual(tpl.render(), "<h1>Static Page Content</h1>")

    def test_variable_interpolation(self):
        tpl = Template("Hello, {{ name }}! Your score is {{ score }}.")
        res = tpl.render({"name": "Alice", "score": 95})
        self.assertEqual(res, "Hello, Alice! Your score is 95.")

    def test_nested_dotted_lookup(self):
        tpl = Template("User: {{ user.profile.first_name }} from {{ user.location.city }}.")
        ctx = {
            "user": {
                "profile": {"first_name": "Bob"},
                "location": {"city": "Malang"},
            }
        }
        res = tpl.render(ctx)
        self.assertEqual(res, "User: Bob from Malang.")

    def test_filters(self):
        # upper and lower
        self.assertEqual(render_template("{{ text | upper }}", {"text": "hello"}), "HELLO")
        self.assertEqual(render_template("{{ text | lower }}", {"text": "WORLD"}), "world")

        # join
        self.assertEqual(
            render_template("Items: {{ items | join(' - ') }}", {"items": ["apple", "banana", "orange"]}),
            "Items: apple - banana - orange",
        )

        # default fallback
        self.assertEqual(
            render_template("{{ title | default('Untitled') }}", {"title": ""}),
            "Untitled",
        )
        self.assertEqual(
            render_template("{{ title | default('Untitled') }}", {"title": "Real Title"}),
            "Real Title",
        )

    def test_if_conditional_branching(self):
        tpl = Template(
            "{% if age >= 18 %}Adult{% else %}Minor{% endif %}"
        )
        self.assertEqual(tpl.render({"age": 20}), "Adult")
        self.assertEqual(tpl.render({"age": 15}), "Minor")

    def test_elif_branching(self):
        tpl = Template(
            "{% if grade == 'A' %}Excellent{% elif grade == 'B' %}Good{% else %}Needs Improvement{% endif %}"
        )
        self.assertEqual(tpl.render({"grade": "A"}), "Excellent")
        self.assertEqual(tpl.render({"grade": "B"}), "Good")
        self.assertEqual(tpl.render({"grade": "C"}), "Needs Improvement")

    def test_for_loop_iteration(self):
        tpl = Template(
            "<ul>{% for item in fruits %}<li>{{ item }}</li>{% endfor %}</ul>"
        )
        ctx = {"fruits": ["Apple", "Mango", "Papaya"]}
        expected = "<ul><li>Apple</li><li>Mango</li><li>Papaya</li></ul>"
        self.assertEqual(tpl.render(ctx), expected)

    def test_nested_loops(self):
        tpl = Template(
            "{% for row in matrix %}[{% for cell in row %}{{ cell }}{% endfor %}]{% endfor %}"
        )
        ctx = {"matrix": [[1, 2], [3, 4]]}
        self.assertEqual(tpl.render(ctx), "[12][34]")

    def test_html_autoescape_and_safe_filter(self):
        # Unescaped by default
        tpl_auto = Template("<p>{{ user_input }}</p>", autoescape=True)
        res_escaped = tpl_auto.render({"user_input": "<script>alert('xss')</script>"})
        self.assertEqual(res_escaped, "<p>&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;</p>")

        # Marked safe with | safe filter
        tpl_safe = Template("<p>{{ user_input | safe }}</p>", autoescape=True)
        res_safe = tpl_safe.render({"user_input": "<b>Bold Content</b>"})
        self.assertEqual(res_safe, "<p><b>Bold Content</b></p>")

    def test_loop_variable_index_and_properties(self):
        tpl = Template(
            "{% for x in items %}{{ loop.index }}:{{ x }}({{ loop.first }},{{ loop.last }})|{% endfor %}"
        )
        res = tpl.render({"items": ["a", "b", "c"]})
        self.assertEqual(res, "1:a(True,False)|2:b(False,False)|3:c(False,True)|")

    def test_nested_loops_with_parent_access(self):
        tpl = Template(
            "{% for row in grid %}{% for col in row %}{{ loop.parent.index }}.{{ loop.index }}:{{ col }} {% endfor %}{% endfor %}"
        )
        ctx = {"grid": [["A", "B"], ["C", "D"]]}
        res = tpl.render(ctx).strip()
        self.assertEqual(res, "1.1:A 1.2:B 2.1:C 2.2:D")

    def test_custom_filter_registration(self):
        tpl = Template("{{ text | shout }}")
        tpl.register_filter("shout", lambda v, _: f"***{str(v).upper()}***")
        self.assertEqual(tpl.render({"text": "whisper"}), "***WHISPER***")

        # Global registration
        register_filter("double_str", lambda v, _: str(v) * 2)
        self.assertEqual(render_template("{{ n | double_str }}", {"n": "Abc"}), "AbcAbc")

    def test_builtin_filters_extended(self):
        # abs and round
        self.assertEqual(render_template("{{ val | abs }}", {"val": -42}), "42")
        self.assertEqual(render_template("{{ val | round(2) }}", {"val": 3.14159}), "3.14")

        # reverse, first, last
        self.assertEqual(render_template("{{ text | reverse }}", {"text": "hello"}), "olleh")
        self.assertEqual(render_template("{{ items | first }}", {"items": ["first", "second"]}), "first")
        self.assertEqual(render_template("{{ items | last }}", {"items": ["first", "second"]}), "second")

        # truncate
        self.assertEqual(render_template("{{ text | truncate(5) }}", {"text": "LongSentence"}), "LongS...")

    def test_whitespace_and_empty_contexts(self):
        tpl = Template("Result: {{ missing | default('empty') }}")
        self.assertEqual(tpl.render({}), "Result: empty")
        self.assertEqual(tpl.render(None), "Result: empty")

    def test_truthiness_and_negation_in_if(self):
        tpl = Template("{% if not is_admin %}Access Denied{% else %}Welcome Admin{% endif %}")
        self.assertEqual(tpl.render({"is_admin": False}), "Access Denied")
        self.assertEqual(tpl.render({"is_admin": True}), "Welcome Admin")

    def test_empty_loop_iteration(self):
        tpl = Template("Items:[{% for item in empty_list %}{{ item }}{% endfor %}]")
        self.assertEqual(tpl.render({"empty_list": []}), "Items:[]")

    def test_template_comments_are_stripped(self):
        """Tests that {# comment #} tags are completely eliminated from output."""
        tpl = Template("Hello {# secret note #}World!")
        self.assertEqual(tpl.render(), "Hello World!")

    def test_for_loop_else_branch_on_empty_iterable(self):
        """Tests that {% else %} in for loop renders when iterable is empty or None."""
        tpl = Template(
            "<ul>{% for item in products %}<li>{{ item }}</li>{% else %}<li>No products available</li>{% endfor %}</ul>"
        )
        self.assertEqual(tpl.render({"products": []}), "<ul><li>No products available</li></ul>")
        self.assertEqual(tpl.render({"products": None}), "<ul><li>No products available</li></ul>")

    def test_for_loop_else_branch_skipped_when_items_exist(self):
        """Tests that {% else %} in for loop is omitted when items exist."""
        tpl = Template(
            "{% for x in numbers %}[{{ x }}]{% else %}EMPTY{% endfor %}"
        )
        self.assertEqual(tpl.render({"numbers": [1, 2]}), "[1][2]")

    def test_compound_boolean_conditions_and_or(self):
        """Tests logical and / or in conditional evaluations."""
        tpl = Template(
            "{% if age >= 18 and has_ticket %}Enter{% else %}Denied{% endif %}"
        )
        self.assertEqual(tpl.render({"age": 21, "has_ticket": True}), "Enter")
        self.assertEqual(tpl.render({"age": 16, "has_ticket": True}), "Denied")
        self.assertEqual(tpl.render({"age": 25, "has_ticket": False}), "Denied")

        tpl_or = Template(
            "{% if is_admin or is_moderator %}Manage{% else %}Read Only{% endif %}"
        )
        self.assertEqual(tpl_or.render({"is_admin": False, "is_moderator": True}), "Manage")
        self.assertEqual(tpl_or.render({"is_admin": False, "is_moderator": False}), "Read Only")

    def test_deep_chained_pipeline_filters(self):
        """Tests chaining 3 or more filters in single expression."""
        tpl = Template("{{ text | trim | upper | reverse }}")
        self.assertEqual(tpl.render({"text": "  python  "}), "NOHTYP")

    def test_multiline_block_tags_parsing(self):
        """Tests multiline tag contents spanning newlines."""
        source = """
        {% if
           score >= 90 %}
           Grade: A
        {% else %}
           Grade: B
        {% endif %}
        """.strip()
        tpl = Template(source)
        res = tpl.render({"score": 95}).strip()
        self.assertEqual(res, "Grade: A")


if __name__ == "__main__":
    unittest.main()


