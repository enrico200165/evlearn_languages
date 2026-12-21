"""Categorie funzionali A-F e X per le parole giapponesi (vedi metriche-studio_3.md).

A funzionale e strutturale; B interazione sociale; C vita professionale; D vita quotidiana e
servizi; E media, attualità e società; F apprendimento e metalinguaggio; X specialistiche,
da rimandare.

Assegnazione provvisoria, molto più grezza di quella fatta a mano per il tedesco:
  1. X: la voce JMdict ha un tag di settore specialistico nei primi due sensi;
  2. B, C, D, F: la parola è negli elenchi qui sotto (scelti a mano, volutamente brevi e
     limitati alle parole più ovvie);
  3. A: parole grammaticali (particelle, ausiliari, congiunzioni, pronomi, numerali, avverbi,
     interiezioni, prefissi e suffissi) e verbi e aggettivi fino al rango 2000;
  4. E: tutto il resto (sostantivi generici, verbi e aggettivi meno frequenti).
Le categorie B, C, D e F sono quindi sottorappresentate rispetto alle quote teoriche.
"""

SPECIALIST_FIELDS = {"med", "law", "math", "chem", "physics", "biol", "zool", "bot", "anat", "astron", "geol", "geom",
                     "Buddh", "Shinto", "mil", "electr", "engr", "food", "MA", "baseb", "sumo", "shogi", "mahj"}
FUNCTION_POS = {"part", "aux", "conj", "pron", "interj", "adnom", "suff", "pref", "num", "adv"}


def _words(text):
    return set(text.split())


B = _words("""話す 話 会う 友達 友人 家族 母 父 兄 姉 弟 妹 子供 夫 妻 彼女 愛 好き 嫌い 嬉しい 楽しい 悲しい
怒る 笑う 泣く 驚く 心配 安心 感謝 謝る 約束 招待 紹介 挨拶 返事 意見 賛成 反対 相談 助ける 手伝う 優しい
親切 失礼 残念 大丈夫 本当 恋人 結婚 恋 寂しい 恥ずかしい 怖い 嫌 好み 趣味 冗談 秘密 喜ぶ 困る 頼む 誘う 祝う""")
C = _words("""仕事 会社 社員 社長 部長 課長 会議 事務所 職場 上司 同僚 給料 契約 企業 経営 業務 業界 営業 販売 製品
商品 取引 顧客 客 予算 計画 目標 結果 成果 責任 担当 管理 準備 報告 資料 書類 面接 就職 転職 採用 勤める
働く 労働 部門 組織 事業 業者 従業員 職員 職業 経験 能力 技術 開発 生産 利益 売り上げ 提案 決定 会員""")
D = _words("""家 部屋 台所 風呂 店 店員 買う 売る 払う 値段 金 お金 円 駅 電車 バス 車 道 空港 切符 予約 荷物 旅行
食べる 飲む 食事 料理 朝 昼 夜 水 米 肉 魚 野菜 果物 病院 医者 薬 病気 熱 頭 体 天気 雨 雪 銀行 郵便 電話
住所 名前 窓 戸 机 椅子 服 靴 傘 鞄 財布 食堂 学校 公園 町 街 村 建物 階 号室 住む 泊まる 乗る 降りる 歩く
走る 洗う 作る 着る 寝る 起きる 開ける 閉める 借りる 貸す 返す 探す 見つける 待つ 渡す 送る 届く 払い""")
F = _words("""言葉 単語 文 文字 漢字 日本語 英語 外国語 意味 辞書 勉強 学ぶ 習う 教える 教師 授業 試験 宿題 練習 覚える
忘れる 読む 書く 発音 文法 例 間違い 質問 答え 問題 説明 理解 翻訳 表現 文章 言語 語 字 声 聞こえる""")


def category_for(row, entry, n):
    """Categoria per una riga della lista; entry è la voce JMdict collegata o None."""
    if entry:
        for sense in entry["senses"][:2]:
            if set(sense["field"]) & SPECIALIST_FIELDS:
                return "X"
    names = {row["lemma"], row["reading"]}
    for cat, words in (("B", B), ("C", C), ("D", D), ("F", F)):
        if names & words:
            return cat
    if row["pos"] in FUNCTION_POS:
        return "A"
    if row["pos"] in ("verb", "adj", "adj_na") and n <= 2000:
        return "A"
    return "E"
