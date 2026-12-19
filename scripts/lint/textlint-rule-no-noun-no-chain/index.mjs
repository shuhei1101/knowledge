// 文体のルール 2・4・5: 1 文の中で、名詞を連体化の「の」で 2 回以上つなぐ連鎖を違反にする。段落と表のセルが対象
import { tokenize } from "kuromojin";

const MESSAGE = "「の」が 2 つ以上続いています（文体のルール 2）";

// 英字の単語の中にある記号。これ以外の記号は連鎖を切る
const WORD_INNER_SYMBOLS = new Set(["-", "_", "."]);

// ASCII の記号（kuromojin は名詞として返却する）
const ASCII_SYMBOL = /^[!-/:-@[-`{-~]+$/;

// インラインコードとリンク（表示名と URL）を同じ長さの 1 つの英字の単語に、<br> を句点に置き換えて、元の位置を保つ
function mask(raw) {
  return raw
    .replace(/`[^`\n]+`/g, (m) => "Ｘ".repeat(m.length))
    .replace(/\[[^\]\n]*\]\([^)\n]*\)/g, (m) => "Ｘ".repeat(m.length))
    .replace(/<br\s*\/?>/g, (m) => "。" + " ".repeat(m.length - 1))
    .replace(/[[*]/g, " ");
}

// 連鎖をつなぐ名詞の並びに含めるトークンか
function isNounLike(token) {
  if (ASCII_SYMBOL.test(token.surface_form)) {
    return WORD_INNER_SYMBOLS.has(token.surface_form);
  }
  if (token.pos === "名詞") {
    return token.pos_detail_1 !== "非自立";
  }
  if (token.pos === "接頭詞") {
    return true;
  }
  return token.pos === "記号" && (token.pos_detail_1 === "アルファベット" || token.pos_detail_1 === "空白");
}

const isRentaiNo = (token) => token.pos === "助詞" && token.pos_detail_1 === "連体化";
const isKakuJoshi = (token) => token.pos === "助詞" && token.pos_detail_1 === "格助詞";
const isSpace = (token) => token.pos === "記号" && token.pos_detail_1 === "空白";

// 違反にする「の」の位置（0 始まり）を返却する
export function findChains(tokens) {
  const found = [];
  // nouns: 直前の「の」（無ければ連鎖の始め）の後ろに続いた名詞の数。links: 名詞の後ろの「の」の位置
  let nouns = 0;
  let links = [];
  const reset = () => {
    nouns = 0;
    links = [];
  };
  for (let i = 0; i < tokens.length; i++) {
    const token = tokens[i];
    // kuromojin はカタカナの語と中黒をまとめて 1 つの名詞で返却することがあるため、中黒を含む名詞は中黒の位置で連鎖を切る。
    // 最初の中黒より前の部分は直前の連鎖に続く名詞として数え、最後の中黒より後ろの部分は次の連鎖の始めにする
    if (token.pos === "名詞" && token.surface_form.includes("・")) {
      if (!token.surface_form.startsWith("・")) {
        nouns++;
        if (links.length >= 2 && nouns === 1) {
          found.push(links[1]);
        }
      }
      reset();
      nouns = token.surface_form.endsWith("・") ? 0 : 1;
      continue;
    }
    if (isNounLike(token)) {
      if (isSpace(token) && nouns === 0) {
        continue;
      }
      nouns++;
      if (links.length >= 2 && nouns === 1) {
        found.push(links[1]);
        reset();
        nouns = 1;
      }
      continue;
    }
    if (nouns > 0 && isRentaiNo(token)) {
      links.push(token.word_position - 1);
      nouns = 0;
      continue;
    }
    const next = tokens[i + 1];
    if (nouns > 0 && isKakuJoshi(token) && next !== undefined && isRentaiNo(next)) {
      links.push(next.word_position - 1);
      nouns = 0;
      i++;
      continue;
    }
    reset();
  }
  return found;
}

export default function (context) {
  const { Syntax, getSource, report, RuleError, locator } = context;
  async function check(node) {
    const tokens = await tokenize(mask(getSource(node)));
    for (const index of findChains(tokens)) {
      report(node, new RuleError(MESSAGE, { padding: locator.range([index, index + 1]) }));
    }
  }
  return {
    [Syntax.Paragraph]: check,
    [Syntax.TableCell]: check,
  };
}
