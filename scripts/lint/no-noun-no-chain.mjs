// 文体のルール 2・4・5（PoC）: 1 文の中で、名詞を連体化の「の」で 2 回以上つなぐ連鎖を違反にする。段落と表のセルが対象
import { tokenize } from "kuromojin";

// インラインコード・リンクの URL を同じ長さの文字に置き換え、元の位置を保つ
function mask(raw) {
  return raw
    .replace(/`[^`\n]+`/g, (m) => "Ｘ".repeat(m.length))
    .replace(/\]\([^)\n]*\)/g, (m) => " ".repeat(m.length))
    .replace(/<br\s*\/?>/g, (m) => "。" + " ".repeat(m.length - 1))
    .replace(/[\[*]/g, " ");
}

// 名詞の一部として扱うトークン（英字・空白・ハイフンなど）
function isNounLike(t) {
  if (t.pos === "名詞" || t.pos === "接頭詞") return true;
  if (t.pos === "記号" && ["アルファベット", "空白"].includes(t.pos_detail_1)) return true;
  // 英字の単語の中の記号（alias-inject・Menu.Item・a_b・a/b）。中黒・矢印・コロンは列挙の区切りとして連鎖を切る
  if (t.pos === "記号" && ["-", "_", ".", "/"].includes(t.surface_form)) return true;
  return false;
}
const isNo = (t) => t.pos === "助詞" && t.pos_detail_1 === "連体化";
const isKaku = (t) => t.pos === "助詞" && t.pos_detail_1 === "格助詞";

export default function (context) {
  const { Syntax, getSource, report, RuleError, locator } = context;
  async function check(node) {
    const text = mask(getSource(node));
    const tokens = await tokenize(text);
    // links: 名詞の並びの後ろの「の」（直前の格助詞を含む）の位置
    let nouns = 0;
    let links = [];
    let startIdx = 0;
    const flush = () => {
      nouns = 0;
      links = [];
    };
    for (let i = 0; i < tokens.length; i++) {
      const t = tokens[i];
      // 「のうち」「のとおり」「のまま」「のため」など、非自立の名詞は連鎖を切る
      if (t.pos === "名詞" && t.pos_detail_1 === "非自立") {
        flush();
        continue;
      }
      if (isNounLike(t)) {
        if (t.pos === "記号" && t.pos_detail_1 === "空白" && nouns === 0) continue;
        if (nouns === 0 && links.length === 0) startIdx = t.word_position - 1;
        if (nouns === 0 && links.length > 0) {
          // 「の」の後ろに名詞が続いた
        }
        nouns++;
        if (links.length >= 2 && links[links.length - 1].closed === false) {
          const at = links[1];
          report(node, new RuleError(`「の」が 2 つ以上続いています（文体のルール 2）: ${text.slice(startIdx, t.word_position - 1 + t.surface_form.length)}`, { padding: locator.range([at.index, at.index + 1]) }));
          flush();
          continue;
        }
        if (links.length > 0) links[links.length - 1].closed = true;
        continue;
      }
      const next = tokens[i + 1];
      if (isNo(t) && nouns > 0) {
        links.push({ index: t.word_position - 1, closed: false });
        nouns = 0;
        continue;
      }
      if (isKaku(t) && next && isNo(next) && nouns > 0) {
        links.push({ index: next.word_position - 1, closed: false });
        nouns = 0;
        i++;
        continue;
      }
      flush();
    }
  }
  return {
    [Syntax.Paragraph]: check,
    [Syntax.TableCell]: check,
  };
}
