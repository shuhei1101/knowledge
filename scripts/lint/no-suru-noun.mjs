// 文体のルール 4（PoC 案 B）: 「サ変名詞＋する＋名詞」を違反にする。段落と表のセルが対象
import { tokenize } from "kuromojin";

function mask(raw) {
  return raw
    .replace(/`[^`\n]+`/g, (m) => "Ｘ".repeat(m.length))
    .replace(/\]\([^)\n]*\)/g, (m) => " ".repeat(m.length))
    .replace(/<br\s*\/?>/g, (m) => "。" + " ".repeat(m.length - 1));
}

export default function (context) {
  const { Syntax, getSource, report, RuleError, locator } = context;
  async function check(node) {
    const tokens = await tokenize(mask(getSource(node)));
    for (let i = 0; i + 2 < tokens.length; i++) {
      const [a, b, c] = [tokens[i], tokens[i + 1], tokens[i + 2]];
      if (a.pos === "名詞" && a.pos_detail_1 === "サ変接続" && b.basic_form === "する" && b.surface_form === "する" && c.pos === "名詞" && !["非自立", "接尾", "代名詞", "数"].includes(c.pos_detail_1)) {
        const at = a.word_position - 1;
        report(node, new RuleError(`「${a.surface_form}する${c.surface_form}」は複合名詞にできます（文体のルール 4）`, { padding: locator.range([at, at + 1]) }));
      }
    }
  }
  return { [Syntax.Paragraph]: check, [Syntax.TableCell]: check };
}
