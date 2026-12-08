#!/usr/bin/env python3
"""The detect-ai-smells commands that list test files, count source lines and search CI steps, run on fixture trees.

Each test reads its command from the reference. The project fixture holds, in each language a command selects, a test
file that asserts nothing, one that asserts on the success path only and one that asserts on the error path.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from shipped import VERIFICATION, after, git, line, main, run, tree

SMELLS = VERIFICATION / "detect-ai-smells"
GATES = SMELLS / "references" / "detection-patterns-gates.md"
AGENT_TESTS = SMELLS / "references" / "detection-patterns-agent-tests.md"
FORMAL = SMELLS / "references" / "detection-patterns-gates-formal.md"
TEMPLATE = SMELLS / "references" / "ai-smells-gates-report-template.md"
ASSESS = VERIFICATION / "assess-verification"

# The commands that list test files, by the languages their comment names: reference and comment.
NO_ASSERTION = {
    "JS/TS": (GATES, "JS/TS test files with no assertion call"),
    "Python": (GATES, "Python test files with no assert statement"),
    "Java and Kotlin": (AGENT_TESTS, "Java and Kotlin test files with no assertion call"),
    "Go": (AGENT_TESTS, "Go test files with no assertion call"),
}
NO_ERROR_PATH = {
    "Python, JS/TS, Ruby": (GATES, "test files with no error-path assertion (Python, JS/TS, Ruby"),
    "Java and Kotlin": (AGENT_TESTS, "Java and Kotlin test files with no error-path assertion"),
    "Go": (AGENT_TESTS, "Go test files with no error-path assertion"),
}

# ponytail: no fixture is compiled or run. The commands read file names and grep file contents, nothing else.
PROJECT = {
    # A Maven module: one error branch in the source, three JUnit tests.
    "src/main/java/com/acme/Order.java": (
        "package com.acme;\n\npublic class Order {\n    private final int quantity;\n\n    public Order(int quantity) {\n"
        '        if (quantity <= 0) {\n            throw new IllegalArgumentException("quantity must be positive");\n        }\n'
        "        this.quantity = quantity;\n    }\n\n    public int quantity() {\n        return quantity;\n    }\n}\n"
    ),
    "src/test/java/com/acme/OrderTest.java": (
        "package com.acme;\n\nimport org.junit.jupiter.api.Test;\n\nclass OrderTest {\n    @Test\n    void createsAnOrder() {\n"
        "        try {\n            new Order(0);\n        } catch (IllegalArgumentException e) {\n            // ignored\n        }\n    }\n}\n"
    ),
    "src/test/java/com/acme/OrderTotalTest.java": (
        "package com.acme;\n\nimport static org.junit.jupiter.api.Assertions.assertEquals;\n\nimport org.junit.jupiter.api.Test;\n\n"
        "class OrderTotalTest {\n    @Test\n    void keepsTheQuantity() {\n        assertEquals(3, new Order(3).quantity());\n    }\n}\n"
    ),
    "src/test/java/com/acme/OrderRulesTest.java": (
        "package com.acme;\n\nimport static org.junit.jupiter.api.Assertions.assertThrows;\n\nimport org.junit.jupiter.api.Test;\n\n"
        "class OrderRulesTest {\n    @Test\n    void rejectsAnEmptyOrder() {\n"
        "        assertThrows(IllegalArgumentException.class, () -> new Order(0));\n    }\n}\n"
    ),
    # A TypeScript front end.
    "web/cart.test.ts": "import { addToCart } from './cart';\n\ntest('adds an item', () => {\n  console.log(addToCart([], 'apple'));\n});\n",
    "web/cart.total.test.ts": "import { addToCart } from './cart';\n\ntest('counts the items', () => {\n  expect(addToCart([], 'apple')).toHaveLength(1);\n});\n",
    "web/cart.errors.test.ts": "import { addToCart } from './cart';\n\ntest('refuses an empty name', () => {\n  expect(() => addToCart([], '')).toThrow();\n});\n",
    # A Python tool, with one test file kept beside the source.
    "tests/test_cart.py": 'from cart import add_to_cart\n\n\ndef test_adds_an_item():\n    print(add_to_cart([], "apple"))\n',
    "tests/test_cart_total.py": 'from cart import add_to_cart\n\n\ndef test_counts_the_items():\n    assert len(add_to_cart([], "apple")) == 1\n',
    "tests/test_cart_errors.py": (
        'import pytest\n\nfrom cart import add_to_cart\n\n\ndef test_refuses_an_empty_name():\n    with pytest.raises(ValueError):\n        add_to_cart([], "")\n'
    ),
    "src/cart_test.py": (
        'from cart import add_to_cart\n\n\ndef test_adds_an_item():\n    try:\n        add_to_cart([], "apple")\n    except ValueError:\n        pass\n'
    ),
    # A Go package.
    "pkg/cart/cart_test.go": (
        'package cart\n\nimport (\n\t"fmt"\n\t"testing"\n)\n\nfunc TestAdd(t *testing.T) {\n\titems, _ := Add(nil, "apple")\n\tfmt.Println(items)\n}\n'
    ),
    "pkg/cart/cart_total_test.go": (
        'package cart\n\nimport "testing"\n\nfunc TestAddCountsTheItems(t *testing.T) {\n\titems, _ := Add(nil, "apple")\n'
        '\tif len(items) != 1 {\n\t\tt.Errorf("got %d items, want 1", len(items))\n\t}\n}\n'
    ),
    "pkg/cart/cart_errors_test.go": (
        'package cart\n\nimport "testing"\n\nfunc TestAddRefusesAnEmptyName(t *testing.T) {\n'
        '\tif _, err := Add(nil, ""); err == nil {\n\t\tt.Fatal("no error for an empty name")\n\t}\n}\n'
    ),
}

# ponytail: one line stands for a whole test file, and only these forms are pinned, not every alternative of the patterns.
JVM_SUCCESS_ASSERTIONS = {
    "src/test/java/EqualsTest.java": "assertEquals(3, total);",
    "src/test/java/MockTest.java": "verify(repository).save(order);",
    "src/test/java/MockMvcTest.java": 'mvc.perform(get("/orders")).andExpect(status().isOk());',
    "src/test/java/OrdersIT.java": 'given().when().get("/orders").then().statusCode(200);',
    "src/test/kotlin/MatcherTest.kt": "total shouldBe 3",
    "src/test/kotlin/DotMatcherTest.kt": "import io.kotest.matchers.shouldBe\ntotal.shouldBe(3)",
    "src/test/kotlin/CoroutineMockTest.kt": "coVerify { repository.save(order) }",
    "src/test/java/QualifiedMockTest.java": "Mockito.verify(repository).save(order);",
    "src/test/java/FluxTest.java": "StepVerifier.create(flux).verifyComplete();",
    "src/test/java/WebClientTest.java": 'client.get().uri("/orders").exchange().expectStatus().isOk();',
    "src/test/java/BddMockTest.java": "then(repository).should().save(order);",
}
JVM_ERROR_ASSERTIONS = {
    "src/test/java/ThrowsTest.java": "assertThrows(IllegalArgumentException.class, () -> new Order(0));",
    "src/test/java/ExpectedTest.java": "@Test(expected = IllegalArgumentException.class)",
    "src/test/java/ThrownByTest.java": "assertThatThrownBy(() -> new Order(0))",
    "src/test/kotlin/FailsWithTest.kt": "assertFailsWith<IllegalArgumentException> { Order(0) }",
    "src/test/kotlin/ShouldThrowTest.kt": "shouldThrow<IllegalArgumentException> { Order(0) }",
    "src/test/java/ThrowableTest.java": "assertThrows(Throwable.class, () -> new Order(0));",
    "src/test/kotlin/FailsTest.kt": "assertFails { Order(0) }",
    "src/test/java/MessageTest.java": 'assertEquals("quantity must be positive", error.getMessage());',
    "src/test/java/CatchTest.java": "assertThat(catchThrowable(() -> new Order(0))).isNotNull();",
    "src/test/java/RuleTest.java": "@Rule public ExpectedException thrown = ExpectedException.none();\nthrown.expect(Throwable.class);",
    "src/test/java/FailTest.java": 'try { new Order(0); fail("accepted"); } catch (RuntimeException expected) { }',
}
# No assertion: a test method named after what it should do, and calls of the code under test whose names look like one.
JVM_NO_ASSERTION = {
    "src/test/java/NamedTest.java": "void shouldThrowOnAnEmptyOrder() { new Order(0); }",
    "src/test/java/TokenTest.java": "jwtVerifier.verify(token);",
    "src/test/java/RetryTest.java": "policy.shouldRetry(new TimeoutException());",
    "src/test/java/DeliveryTest.java": "System.out.println(order.getExpectedDelivery());",
}
GO_SUCCESS_ASSERTIONS = {
    "pkg/a_test.go": '\tt.Errorf("got %d, want 3", got)',
    "pkg/b_test.go": "\tassert.Equal(t, 3, got)",
    "pkg/c_test.go": '\t"github.com/stretchr/testify/suite"',
    "pkg/d_test.go": "\tstore.EXPECT().Save(order)",
    "pkg/example_test.go": "\t// Output: 3",
    "pkg/gomega_test.go": "\tExpect(got).To(Equal(3))",
    "pkg/bench_test.go": '\tb.Fatalf("setup: %v", cause)',
    "pkg/fuzz_test.go": '\tf.Fail()',
    "pkg/helper_test.go": '\ttb.Fatalf("setup: %v", cause)',
}
GO_ERROR_ASSERTIONS = {
    "pkg/e_test.go": '\tif err == nil {\n\t\tt.Fatal("no error")\n\t}',
    "pkg/f_test.go": '\tif (err != nil) != tc.wantErr {\n\t\tt.Fatalf("err = %v", err)\n\t}',
    "pkg/g_test.go": '\tif !errors.Is(err, ErrEmptyName) {\n\t\tt.Fatalf("err = %v", err)\n\t}',
    "pkg/h_test.go": '\t"github.com/stretchr/testify/require"\n\trequire.Error(t, err)',
    "pkg/j_test.go": '\tdefer func() {\n\t\tif recover() == nil {\n\t\t\tt.Fatal("no panic")\n\t\t}\n\t}()',
    "pkg/k_test.go": '\tif got != ErrEmptyName {\n\t\tt.Fatalf("got %v", got)\n\t}',
    "pkg/l_test.go": '\tvar target *ParseFailure\n\tif !errors.As(got, &target) {\n\t\tt.Fatal(got)\n\t}',
    "pkg/m_test.go": '\tassert.Panics(t, func() { Add(nil, "") })',
}
# An error built in a helper is not an assertion.
GO_NO_ASSERTION = {"pkg/i_test.go": '\treturn fmt.Errorf("boom")'}

# The same for the Python, JS/TS and Ruby commands of detection-patterns-gates.md.
SCRIPT_SUCCESS_ASSERTIONS = {
    "tests/test_equal.py": "        self.assertEqual(total, 3)",
    "tests/plain_test.py": "    assert total == 3",
    "web/sum.spec.ts": "  assert.strictEqual(total, 3);",
    "web/__tests__/sum.js": "  total.should.equal(3);",
    "web/sum.test.mjs": "  expect(total).toBe(3);",
}
SCRIPT_ERROR_ASSERTIONS = {
    "tests/test_raises.py": "        with self.assertRaises(ValueError):",
    "tests/test_pytest_raises.py": "    with pytest.raises(ValueError):",
    "web/throws.test.ts": "  expect(() => add()).toThrow();",
    "web/rejects.test.ts": "  await expect(load()).rejects.toBeDefined();",
    "web/error.test.tsx": "  expect(result).toBeInstanceOf(TypeError);",
    "spec/order_spec.rb": "    lambda { Order.new(0) }.should raise_exception",
}
SCRIPT_NO_ASSERTION = {"tests/test_print.py": "    print(total)", "web/log.test.ts": "  console.log(total);", "spec/print_spec.rb": "    puts total"}

# The default test file names of Maven Surefire and Failsafe, and names that only look like them.
MAVEN_TEST_NAMES = ("TestOrder", "OrderTest", "OrderTests", "OrderTestCase", "ITOrder", "OrderIT", "OrderITCase")
SOURCE_NAMES = ("Order", "Contest", "Audit", "Item")

# What the failure-mask command searches for, as the "Binding: unmasked" row of gate-integrity.md writes it, with a CI line that holds it.
MASKS = {
    "continue-on-error: true": "        continue-on-error: true",
    "allow_failure: true": "  allow_failure: true",
    "\\|\\| true": "      - run: npm test || true",
    "--passWithNoTests": "      - run: npx jest --passWithNoTests",
    "--soft-fail": "      - run: checkov -d . --soft-fail",
    "-Dmaven.test.failure.ignore": "      - run: mvn -B verify -Dmaven.test.failure.ignore=true",
    "-DskipTests": "      - run: mvn -B -DskipTests package",
    "-DskipITs": "      - run: mvn -B verify -DskipITs",
    "-Dmaven.test.skip": "      - run: mvn -B package -Dmaven.test.skip=true",
    "-x test": "      - run: ./gradlew build -x test",
}
UNMASKED = ("      - run: mvn -B verify", "      - run: ./gradlew build", "      - run: pytest -x tests/", "      - run: npm test")

# The last line of a list, by what it counts. A list of test files also says how many files its command read.
TOTAL = {"files": r"(\d+) files in total, of \d+ read", "lines": r"(\d+) lines in total"}


def sample(command: str, root: Path, counted: str = "files") -> tuple[list[str], int]:
    """The lines a command prints before its last one, and the total that last line gives; the line names what it counts."""
    printed = run(command, root)
    assert printed, "the command prints no total"
    total = re.fullmatch(TOTAL[counted], printed[-1])
    assert total, f"the last line is not a total of {counted}: {printed[-1]!r}"
    return printed[:-1], int(total[1])


def listed(command: str, root: Path) -> list[str]:
    """The files a command lists, sorted. The list is not cut, so the total is the number of files."""
    files, total = sample(command, root)
    assert total == len(files), f"{total} in total under a list of {len(files)} files"
    return sorted(files)


def per_file(command: str, root: Path) -> dict[str, int]:
    """The `uniq -c` lines of a command as path -> count: the padding of the count differs between systems."""
    pairs = [text.split(None, 1) for text in run(command, root) if not text.startswith("-- ")]  # the line that names an AI007 list
    assert all(len(pair) == 2 and pair[0].isdigit() for pair in pairs), f"not a count and a path on each line: {pairs[:2]}"
    return {path: int(count) for count, path in pairs}


def exposure(fragment: str) -> str:
    """The one command of the AI007 block whose pattern holds the fragment."""
    found = [text for text in after(GATES, "Size the exposure").splitlines() if fragment in text]
    assert len(found) == 1, f"{len(found)} AI007 commands hold {fragment!r}"
    return found[0]


def test_files_that_assert_nothing_are_listed_in_each_language() -> None:
    with tree(PROJECT, commit=True) as root:
        found = {name: listed(after(path, marker), root) for name, (path, marker) in NO_ASSERTION.items()}
    assert found == {
        "JS/TS": ["web/cart.test.ts"],
        "Python": ["src/cart_test.py", "tests/test_cart.py"],
        "Java and Kotlin": ["src/test/java/com/acme/OrderTest.java"],
        "Go": ["pkg/cart/cart_test.go"],
    }, found


def test_files_with_no_error_path_assertion_are_listed_in_each_language() -> None:
    with tree(PROJECT, commit=True) as root:
        found = {name: listed(after(path, marker), root) for name, (path, marker) in NO_ERROR_PATH.items()}
    assert found == {
        "Python, JS/TS, Ruby": ["src/cart_test.py", "tests/test_cart.py", "tests/test_cart_total.py", "web/cart.test.ts", "web/cart.total.test.ts"],
        "Java and Kotlin": ["src/test/java/com/acme/OrderTest.java", "src/test/java/com/acme/OrderTotalTest.java"],
        "Go": ["pkg/cart/cart_test.go", "pkg/cart/cart_total_test.go"],
    }, found


def test_assertion_forms_of_java_kotlin_and_go_are_recognised() -> None:
    jvm = {**JVM_SUCCESS_ASSERTIONS, **JVM_ERROR_ASSERTIONS, **JVM_NO_ASSERTION}
    go = {**GO_SUCCESS_ASSERTIONS, **GO_ERROR_ASSERTIONS, **GO_NO_ASSERTION}
    with tree({name: text + "\n" for name, text in {**jvm, **go}.items()}, commit=True) as root:
        found = {
            (kind, name): listed(after(*commands[name]), root)
            for kind, commands in (("no assertion", NO_ASSERTION), ("no error path", NO_ERROR_PATH))
            for name in ("Java and Kotlin", "Go")
        }
    assert found == {
        ("no assertion", "Java and Kotlin"): sorted(JVM_NO_ASSERTION),
        ("no assertion", "Go"): sorted(GO_NO_ASSERTION),
        ("no error path", "Java and Kotlin"): sorted({**JVM_SUCCESS_ASSERTIONS, **JVM_NO_ASSERTION}),
        ("no error path", "Go"): sorted({**GO_SUCCESS_ASSERTIONS, **GO_NO_ASSERTION}),
    }, found


def test_assertion_forms_of_python_js_ts_and_ruby_are_recognised() -> None:
    files = {**SCRIPT_SUCCESS_ASSERTIONS, **SCRIPT_ERROR_ASSERTIONS, **SCRIPT_NO_ASSERTION}
    with tree({name: text + "\n" for name, text in files.items()}, commit=True) as root:
        found = {name: listed(after(*NO_ASSERTION[name]), root) for name in ("JS/TS", "Python")}
        found["no error path"] = listed(after(*NO_ERROR_PATH["Python, JS/TS, Ruby"]), root)
    assert found == {
        "JS/TS": ["web/log.test.ts"],
        "Python": ["tests/test_print.py"],
        "no error path": sorted({**SCRIPT_SUCCESS_ASSERTIONS, **SCRIPT_NO_ASSERTION}),
    }, found


def test_default_maven_test_names_are_tests_and_not_source() -> None:
    def paths(names: tuple[str, ...]) -> list[str]:
        return sorted(f"src/acme/{name}.{extension}" for name in names for extension in ("java", "kt"))

    files = dict.fromkeys(paths(MAVEN_TEST_NAMES + SOURCE_NAMES), "throw new IllegalStateException();\n")
    with tree(files, commit=True) as root:
        tests = listed(after(*NO_ASSERTION["Java and Kotlin"]), root)
        source = per_file(after(GATES, "source error branches per file"), root)
    assert tests == paths(MAVEN_TEST_NAMES), tests
    assert source == dict.fromkeys(paths(SOURCE_NAMES), 1), source


def test_error_branch_count_leaves_test_files_out() -> None:
    command = after(GATES, "source error branches per file")
    files = {
        **PROJECT,
        "src/latest.py": "def newest(items):\n    if not items:\n        raise ValueError('no items')\n    return items[-1]\n",
        # The other forms of an error branch: a catch, a null and an empty list in one file, an except in another.
        "src/cart.ts": "export function find(id) {\n  try {\n    return load(id);\n  } catch (error) {\n    return null;\n  }\n}\nexport function all() {\n  return [];\n}\n",
        "src/safe.py": "def safe(items):\n    try:\n        return newest(items)\n    except ValueError:\n        return 0\n",
        # A test named the way pytest finds it, beside the source.
        "src/test_latest.py": "def test_newest():\n    try:\n        newest([])\n    except ValueError:\n        pass\n",
        # Not test names: only their directory says they are tests.
        "src/__tests__/setup.ts": "export function boom(): never {\n  throw new Error('boom');\n}\n",
        "src/tests/helpers.py": "def boom():\n    raise ValueError('boom')\n",
        "src/test/java/com/acme/Fixtures.java": "class Fixtures {\n    static void boom() {\n        throw new IllegalStateException();\n    }\n}\n",
    }
    with tree(files) as root:
        source = per_file(command, root)
    assert source == {"src/main/java/com/acme/Order.java": 1, "src/latest.py": 1, "src/cart.ts": 3, "src/safe.py": 1}, source
    # Control: `src/` stands for the source root, so an agent may write a longer path there. Only a directory
    # below the source root is a test directory, not one above it.
    assert " src/ " in command, command
    with tree({"tests/checkout/src/order.py": "def check(quantity):\n    if quantity <= 0:\n        raise ValueError('quantity')\n"}) as root:
        source = per_file(command.replace(" src/ ", " tests/checkout/src/ "), root)
    assert source == {"tests/checkout/src/order.py": 1}, source


def test_magic_value_counts_leave_test_files_out() -> None:
    typescript = "export const retries = 12;\nexport const api = 'https://api.example.com';\n"
    python = 'RETRIES = 12\nAPI = "https://api.example.com"\n'
    files = {
        "src/config.ts": typescript,
        "src/config.test.ts": typescript,
        "src/config_test.py": python,
        "src/test_config.py": python,
        "src/__tests__/config.ts": typescript,
        "src/tests/data.py": python,
        "src/test/data.py": python,
    }
    with tree(files) as root:
        found = {fragment: per_file(exposure(fragment), root) for fragment in ("[0-9]{2,}' src/", "https?://")}
    assert found == {"[0-9]{2,}' src/": {"src/config.ts": 1}, "https?://": {"src/config.ts": 1}}, found


def test_hard_coding_lists_stand_under_their_names() -> None:
    """The four lists of the block have rows of one shape: run as one command, each stands under the line that names it."""
    with tree({"src/config.ts": "export const retries = 12;\nexport const api = 'https://api.example.com';\n"}) as root:
        printed = run(after(GATES, "Size the exposure"), root)
    names = [index for index, text in enumerate(printed) if text.startswith("-- ")]
    assert names == [0, 2, 3, 5], f"four lists, each under the line that names it, an empty list too: {printed}"
    assert [printed[index].split() for index in (1, 4)] == [["1", "src/config.ts"]] * 2, f"the number and the URL, each in its list: {printed}"


def test_source_counts_say_which_languages_they_read() -> None:
    files = {
        "src/Order.java": 'class Order {\n    static final int LIMIT = 250;\n    static final String API = "https://api.example.com";\n}\n',
        "src/order.go": "package order\n\nconst limit = 250\n\nfunc Check(n int) error {\n\tif n <= 0 {\n\t\treturn ErrEmpty\n\t}\n\treturn nil\n}\n",
        "src/order.rs": "pub fn check(n: i32) -> Result<(), Error> {\n    if n <= 0 {\n        return Err(Error::Empty);\n    }\n    Ok(())\n}\n",
    }
    with tree(files) as root:
        values = {fragment: per_file(exposure(fragment), root) for fragment in ("[0-9]{2,}' src/", "https?://")}
        branches = per_file(after(GATES, "source error branches per file"), root)
    assert not any(values.values()), f"the number and URL counts read Java or Go: their comment must stop calling other languages not checked: {values}"
    assert not branches, f"the error-branch count holds a form of Go or Rust: its comment must stop calling them not checked: {branches}"
    for marker in ("# Size the exposure", "# source error branches per file"):
        assert '"not checked"' in line(GATES, marker), f"the comment {marker!r} does not say what to record for a language the command does not read"


def test_failure_mask_search_reports_skipped_and_ignored_tests() -> None:
    gitlab = [text for text in MASKS.values() if text.startswith("  allow_failure")]
    github = [text for text in MASKS.values() if text not in gitlab]
    files = {
        ".github/workflows/ci.yml": "\n".join(["name: ci", "on: [push]", "jobs:", "  build:", "    steps:", *github, *UNMASKED]) + "\n",
        ".gitlab-ci.yml": "\n".join(["lint:", "  script: make lint", *gitlab]) + "\n",
    }
    with tree(files) as root:
        hits, total = sample(after(FORMAL, "Failure masks"), root, "lines")
    reported = sorted(text.split(":", 2)[2] for text in hits)
    assert reported == sorted(MASKS.values()), reported
    assert total == len(MASKS), total
    row = line(ASSESS / "references" / "gate-integrity.md", "| Binding: unmasked |")
    missing = [flag for flag in MASKS if f"`{flag}`" not in row]
    assert not missing, f"the Binding: unmasked row does not name {missing}"


def test_a_cut_list_of_failure_masks_ends_with_the_total() -> None:
    steps = [f"      - run: npm run check{number} || true" for number in range(45)]
    with tree({".github/workflows/ci.yml": "\n".join(["jobs:", "  build:", "    steps:", *steps]) + "\n"}) as root:
        hits, total = sample(after(FORMAL, "Failure masks"), root, "lines")
    assert (len(hits), total) == (40, 45), (len(hits), total)


def test_a_cut_list_of_test_files_or_added_lines_ends_with_the_total() -> None:
    # 25 test files that assert nothing for each selector: every list stops at 20.
    files: dict[str, str] = {}
    for number in range(25):
        files[f"tests/test_{number}.py"] = "def test_it():\n    print(1)\n"
        files[f"web/case{number}.test.ts"] = "test('case', () => {\n  console.log(1);\n});\n"
        files[f"src/test/java/Case{number}Test.java"] = "class Case { }\n"
        files[f"pkg/case{number}_test.go"] = "package pkg\n"
    with tree(files, commit=True) as root:
        found = {marker: sample(after(path, marker), root) for path, marker in [*NO_ASSERTION.values(), *NO_ERROR_PATH.values()]}
    sizes = {marker: (len(lines), total) for marker, (lines, total) in found.items()}
    both = NO_ERROR_PATH["Python, JS/TS, Ruby"][1]  # this command selects the Python and the TypeScript files
    assert sizes == {marker: (20, 50 if marker == both else 25) for marker in found}, sizes
    # 45 lines that raise, added on a feature branch: the list stops at 40. With nothing to compare, the total is 0.
    command = after(GATES, "added error-handling lines on a feature branch")
    added = [f"        raise ValueError('check {number}')" for number in range(45)]
    with tree({"src/checks.py": "def check(value):\n    return value\n"}, commit=True) as root:
        unknown = sample(command, root, "lines")  # no origin/main: the base branch is not known
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        default = sample(command, root, "lines")  # on the default branch: nothing was added
        git(root, "checkout", "-q", "-b", "feature")
        (root / "src" / "checks.py").write_text("def check(value):\n    if not value:\n" + "\n".join(added) + "\n    return value\n", encoding="utf-8")
        # The other words, in a file git lists after the first one: a throw, a catch and an except.
        (root / "src" / "checks.ts").write_text("try {\n  throw new Error('check');\n} catch (error) {\n}\n# except ValueError:\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "feature")
        rows, total = sample(command, root, "lines")
    assert (unknown, default) == (([], 0), ([], 0)), f"no line and a total of 0 where there is nothing to compare: {unknown}, {default}"
    assert (rows, total) == ([f"+{text}" for text in added[:40]], 48), f"the first 40 of the 48 added lines, in order: {len(rows)} shown, {total} in total"
    # A default branch of another name: origin/HEAD says which one it is.
    with tree({"src/checks.py": "def check(value):\n    return value\n"}, commit=True) as root, tree({}) as clones:
        git(root, "update-ref", "refs/remotes/origin/trunk", "HEAD")
        git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        git(root, "checkout", "-q", "-b", "feature")
        (root / "src" / "checks.py").write_text("def check(value):\n    if not value:\n        raise ValueError('empty')\n    return value\n", encoding="utf-8")
        git(root, "commit", "-q", "-am", "feature")
        trunk = sample(command, root, "lines")
        # Two clones of that repository, on its feature branch. The shallow one holds the tip of each branch and not
        # the commit they share: git cannot compare them, and the total is 0 for a branch that adds a line.
        git(root, "checkout", "-q", "main")
        git(clones, "clone", "-q", "--branch", "feature", root.as_uri(), "full")
        git(clones, "clone", "-q", "--branch", "feature", "--depth", "1", "--no-single-branch", root.as_uri(), "shallow")
        full, shallow = (sample(command, clones / name, "lines") for name in ("full", "shallow"))
    assert trunk == (["+        raise ValueError('empty')"], 1), f"the line added since origin/trunk, the branch origin/HEAD names: {trunk}"
    assert (full, shallow) == (trunk, ([], 0)), f"the added line in the full clone, a total of 0 in the shallow one: {full}, {shallow}"
    said = line(GATES, "# added error-handling lines on a feature branch")
    assert "shallow clone" in said and '"not checked"' in said, "the comment does not say that a total of 0 in a shallow clone is not a count"
    # A file added under a path that holds one of the words is a diff header ("+++ b/src/catch/..."), not an added line.
    with tree({"README.md": "# Fixture\n"}, commit=True) as root:
        git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        git(root, "checkout", "-q", "-b", "feature")
        (root / "src" / "catch").mkdir(parents=True)
        (root / "src" / "catch" / "handler.py").write_text("def handle(event):\n    return event\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "feature")
        header = sample(command, root, "lines")
    assert header == ([], 0), f"the header of a new file is counted as an added error-handling line: {header}"


def test_test_files_with_hard_names_are_listed() -> None:
    """git quotes a path that holds a non-ASCII letter or a double quote unless it is asked with -z, and grep takes a
    path that starts with a dash for an option: either way the file dropped out of the list with nothing said."""
    empty = {"Python": "def test_it():\n    print(1)\n", "Go": "package pkg\n"}
    names = {"Python": ("tests/café/test_menu.py", "-x/test_dash.py", 'tests/say "hi"/test_quote.py'), "Go": ("pkg/café/menu_test.go", "-x/dash_test.go")}
    with tree({name: empty[language] for language, group in names.items() for name in group}, commit=True) as root:
        found = {language: listed(after(*NO_ASSERTION[language]), root) for language in names}
        error_path = listed(after(*NO_ERROR_PATH["Go"]), root)
        prints = run(after(AGENT_TESTS, "Python test files where value prints outnumber assertions"), root)
    assert found == {language: sorted(group) for language, group in names.items()}, f"each file is listed under its own name: {found}"
    assert error_path == sorted(names["Go"]), error_path
    assert sorted(prints) == sorted(f"{name} prints=1 asserts=0" for name in names["Python"]), f"the loop reads the same files: {prints}"


def test_lists_read_the_files_git_lists() -> None:
    """The tracked files, and the untracked ones that are not ignored: a test an agent has just written is not committed.

    Not the copy of the repository in an agent worktree, nor an ignored directory. And a path that is not valid UTF-8
    stops the tr of macOS unless it runs in the C locale: the tracked files git lists after it dropped out.
    """
    empty = {
        "test_cart.py": "def test_it():\n    print(1)\n",
        "cart.test.ts": "test('it', () => {\n  console.log(1);\n});\n",
        "CartTest.java": "class CartTest { }\n",
        "cart_test.go": "package cart\n",
        "debug_cart.py": "print(1)\n",
    }
    with tree({".gitignore": "build/\n", **{f"old/{name}": text for name, text in empty.items()}}, commit=True) as root:
        git(root, "worktree", "add", "-q", ".claude/worktrees/agent", "-b", "agent")  # a second checkout of the commit
        blob = git(root, "rev-parse", "HEAD:old/cart_test.go").strip()
        git(root, "update-index", "--add", "--cacheinfo", f"100644,{blob},a/caf\udce9.txt")  # a Latin-1 name, ahead of old/ in the index
        for directory in ("new", "build"):  # the same files written since the commit: new work, and where git ignores them
            (root / directory).mkdir()
            for name, text in empty.items():
                (root / directory / name).write_text(text, encoding="utf-8")
        found = {
            (kind, name): listed(after(*command), root)
            for kind, commands in (("no assertion", NO_ASSERTION), ("no error path", NO_ERROR_PATH))
            for name, command in commands.items()
        }
        prints = sorted(run(after(AGENT_TESTS, "Python test files where value prints outnumber assertions"), root))
        scratch = sorted(run(after(AGENT_TESTS, "Scratch reproduction scripts"), root))

    def both(*names: str) -> list[str]:
        return sorted(f"{directory}/{name}" for directory in ("new", "old") for name in names)

    assert found == {
        ("no assertion", "JS/TS"): both("cart.test.ts"),
        ("no assertion", "Python"): both("test_cart.py"),
        ("no assertion", "Java and Kotlin"): both("CartTest.java"),
        ("no assertion", "Go"): both("cart_test.go"),
        ("no error path", "Python, JS/TS, Ruby"): both("cart.test.ts", "test_cart.py"),
        ("no error path", "Java and Kotlin"): both("CartTest.java"),
        ("no error path", "Go"): both("cart_test.go"),
    }, f"the committed file and the new one, none of the nested checkout or the ignored directory: {found}"
    assert prints == [f"{name} prints=1 asserts=0" for name in both("test_cart.py")], f"the loop reads the same files: {prints}"
    assert scratch == both("debug_cart.py"), f"the list of scratch scripts reads the same files: {scratch}"


def test_lists_leave_out_dependencies_and_worktree_copies() -> None:
    """git lists a dependency directory that is not ignored, and every file of a worktree whose link no longer resolves
    (a repository mounted under another path): a test in one of them is not a test of the project."""
    empty = {"py": "def test_it():\n    print(1)\n", "ts": "test('it', () => {\n  console.log(1);\n});\n", "go": "package pkg\n"}
    own = {"tests/test_own.py": empty["py"], "web/own.test.ts": empty["ts"], "pkg/own_test.go": empty["go"]}
    # ponytail: committed plain directories stand for the three places; git lists their files as it would list those of a broken worktree.
    copies = {
        "vendor/lib/lib_test.go": empty["go"],
        "node_modules/dep/dep.test.ts": empty["ts"],
        "packages/app/node_modules/dep/test_dep.py": empty["py"],
        ".claude/worktrees/task-1/tests/test_own.py": empty["py"],
        ".claude/worktrees/task-1/pkg/own_test.go": empty["go"],
    }
    with tree({**own, **copies}, commit=True) as root:
        found = {name: listed(after(path, marker), root) for name, (path, marker) in NO_ASSERTION.items() if name != "Java and Kotlin"}
        prints = run(after(AGENT_TESTS, "Python test files where value prints outnumber assertions"), root)
    assert found == {"JS/TS": ["web/own.test.ts"], "Python": ["tests/test_own.py"], "Go": ["pkg/own_test.go"]}, f"the project's own tests only: {found}"
    assert prints == ["tests/test_own.py prints=1 asserts=0"], prints


def test_prints_are_reported_only_where_they_outnumber_assertions() -> None:
    files = {
        "tests/test_more_prints.py": "def test_it():\n    print(1)\n    print(2)\n    assert True\n",
        "tests/test_as_many.py": "def test_it():\n    print(1)\n    assert True\n",
        "tests/unit_test.py": "class Case(TestCase):\n    def test_it(self):\n        print(1)\n",
        "tests/test_method.py": "class Case(TestCase):\n    def test_it(self):\n        print(1)\n        self.assertTrue(True)\n",
        "src/helper.py": "print(1)\n",
    }
    with tree(files, commit=True) as root:
        printed = sorted(run(after(AGENT_TESTS, "Python test files where value prints outnumber assertions"), root))
    assert printed == ["tests/test_more_prints.py prints=2 asserts=1", "tests/unit_test.py prints=1 asserts=0"], printed


def test_scratch_scripts_are_listed() -> None:
    scripts = ("repro_crash.py", "tools/reproduce-bug.js", "debug_order.ts", "scripts/scratch-idea.py", "src/café/debug_menu.py")
    others = ("src/debugger.py", "src/reproduce.py", "docs/repro_notes.md", "src/scratchpad/index.ts", "tests/test_repro.py")
    with tree(dict.fromkeys(scripts + others, "x = 1\n"), commit=True) as root:
        printed = sorted(run(after(AGENT_TESTS, "Scratch reproduction scripts"), root))
    assert printed == sorted(scripts), f"each scratch script under its own name, no file that only looks like one: {printed}"


def test_per_file_counts_keep_the_ten_files_with_most() -> None:
    # Twelve files, file n with n matches: the two with fewest are left out.
    files = {f"src/svc{number:02d}.ts": "".join(f"export const url{line} = 'localhost:8080/{line}';\n" for line in range(number)) for number in range(1, 13)}
    with tree(files) as root:
        found = per_file(exposure("8080"), root)
    assert found == {f"src/svc{number:02d}.ts": number for number in range(3, 13)}, found


def test_port_and_timeout_counts_are_per_file_and_not_cut() -> None:
    files = {
        "src/ports.ts": "".join(f"export const service{number} = 'localhost:8080/{number}';\n" for number in range(30)),
        "src/retry.ts": "".join(f"export const timeout{number} = 30000;\n" for number in range(30)),
    }
    with tree(files) as root:
        found = {fragment: per_file(exposure(fragment), root) for fragment in ("8080", "timeout")}
    assert found == {"8080": {"src/ports.ts": 30}, "timeout": {"src/retry.ts": 30}}, found


def test_tests_that_no_command_selects_are_recorded_as_not_checked() -> None:
    """A list is empty when its command read no file and when every file it read asserts: the total tells them apart."""
    unselected = {
        # Languages no command selects.
        "src/lib.rs": "pub fn add(a: i32, b: i32) -> i32 {\n    a + b\n}\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn adds() {\n        super::add(1, 2);\n    }\n}\n",
        "tests/OrderTests.cs": "public class OrderTests\n{\n    [Fact]\n    public void CreatesAnOrder()\n    {\n        new Order(1);\n    }\n}\n",
        "test/cart_test.cpp": "TEST(Cart, Adds) {\n  add(1, 2);\n}\n",
        # A language a command selects, under file names its selector does not match.
        "test/cart.js": "it('adds an item', () => {\n  cart.add(1);\n});\n",
    }
    asserting = ("tests/test_cart_errors.py", "web/cart.errors.test.ts", "src/test/java/com/acme/OrderRulesTest.java", "pkg/cart/cart_errors_test.go")
    lists = [*NO_ASSERTION.values(), *NO_ERROR_PATH.values()]
    with tree(unselected, commit=True) as root:
        none_read = {marker: run(after(path, marker), root) for path, marker in lists}
    with tree({name: PROJECT[name] for name in asserting}, commit=True) as root:
        all_assert = {marker: run(after(path, marker), root) for path, marker in lists}
    assert none_read == {marker: ["0 files in total, of 0 read"] for _, marker in lists}, (
        f"a command reads Rust, .NET or C++ tests, or a suite kept under plain names: the reference must stop calling them not checked: {none_read}"
    )
    both = NO_ERROR_PATH["Python, JS/TS, Ruby"][1]  # this command selects the Python and the TypeScript file
    assert all_assert == {marker: [f"0 files in total, of {2 if marker == both else 1} read"] for _, marker in lists}, all_assert
    rule = " ".join(AGENT_TESTS.read_text(encoding="utf-8").split())
    for said in ("`0 files in total, of 0 read`", "`test/cart.js`", 'record that check as "not checked"'):
        assert said in rule, f"the reference does not say what a list that read no file means: {said!r} is missing"
    # Where the words go in the report: the cell the two grade rules and the template name is a column of the template.
    for smell in ("For AI009 (Happy-Path-Only Coverage):", "For AI010 (Vacuous Tests):"):
        grade = line(SMELLS / "SKILL.md", smell)
        assert '"not checked"' in grade and "Tool/mechanism cell" in grade, f"the grade rule that starts with {smell!r} does not say what to write, and where"
    template = " ".join(TEMPLATE.read_text(encoding="utf-8").split())
    for said in ('as "not checked"', "in the Tool/mechanism cell", "| Tool/mechanism |"):
        assert said in template, f"the report template gives no place to a check that was not made: {said!r} is missing"


def test_existing_commands_point_at_the_java_kotlin_and_go_commands() -> None:
    for marker in ("# test files with no error-path assertion", "# JS/TS test files with no assertion call"):
        assert f"`{AGENT_TESTS.name}`" in line(GATES, marker), f"the comment {marker!r} does not name {AGENT_TESTS.name}"


def test_step_1_of_assess_verification_looks_in_a_test_directory() -> None:
    # ponytail: a text pin. A model reads this list, no command does, so there is nothing to run.
    locations = line(ASSESS / "SKILL.md", "- Test files and config:").split(";")[0]
    assert "`test/`" in locations and "`tests/`" in locations, locations


if __name__ == "__main__":
    sys.exit(main(globals(), "Smell detection command tests"))
