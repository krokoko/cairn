/**
 * Skills and references carry no external URLs (docs/DESIGN_GUIDELINES.md, "Reference documents").
 * The one allowed target is the landscape pointer in toolchain-catalog.md.
 */

"use strict";

const ALLOWED = [
  { file: /\/references\/toolchain-catalog\.md$/, url: /^https:\/\/krokoko\.github\.io\/verification-landscape\// },
];

module.exports = {
  names: ["skill-no-external-urls", "SKILL003"],
  description: "Skills and references must not contain external URLs",
  tags: ["skill", "links"],
  parser: "none",
  function: function noExternalUrls(params, onError) {
    const name = params.name.replace(/\\/g, "/");
    if (!/(^|\/)skills\/[^/]+\/(SKILL\.md|references\/.+\.md)$/.test(name)) {
      return;
    }
    const check = (line, lineNumber) => {
      for (const match of line.matchAll(/https?:\/\/[^\s)>\]"'`]+/g)) {
        const url = match[0];
        if (ALLOWED.some((entry) => entry.file.test(name) && entry.url.test(url))) {
          continue;
        }
        onError({
          lineNumber,
          detail: `External URL in a skill or reference: ${url}. Put source URLs in the pull request description.`,
          context: line.slice(0, 80),
        });
      }
    };
    // Frontmatter is not part of params.lines; report its URLs on the first body line.
    (params.frontMatterLines || []).forEach((line) => check(line, 1));
    params.lines.forEach((line, index) => check(line, index + 1));
  },
};
