# 数理的前提に忠実な AI 数値コード生成

## 研究計画，実験プロトコル，ワークスペース設計

- 作業名：Faithful Numerics Benchmark
- 推奨リポジトリ名：`faithful-numerics-benchmark`
- 文書版：0.1
- 日付：2026-07-19
- 状態：初期計画，ADR-001〜006 承認済み

この文書は，本研究の意図，実験上の原則，課題設計，評価規準，ワークスペース構成を定める最上位文書である．個別の実装判断が本書と衝突する場合は，本書を優先する．研究の方向を変える場合には，理由と影響を新しい ADR に記録し，既存 ADR を明示的に置き換える．実験結果に合わせて，過去のプロンプト，評価規準，課題の意味を遡及的に変更してはならない．

---

## 1. 研究の意図と背景

数学論文では，関数や数値計算手法は，その定義域や仮定の下で記述される．例えば，逆数を含む式では分母が非零であること，平方根を含む式では根号内が非負であることが，定理の仮定または先行する議論から分かっている．このとき，論文中の式は通常，`1/x` や `sqrt(y)` とそのまま書かれる．定義域外の値をどのように処理するかは，その数学的対象の定義には含まれない．

一方，AI coding agent や汎用的なコード生成モデルは，入力条件が明記されていても，関数本体に防御的な条件分岐を追加する傾向がある．さらに重大なのは，単に例外を送出するだけでなく，`sqrt(max(y, 0))`，分母への epsilon 加算，確率の clip，行列への対角摂動，擬似逆行列への fallback といった，計算対象そのものを変更する処置を無断で挿入し得ることである．これらは実装を「止まりにくく」する低コストな方法だが，論文に記された数式とは別の計算を実行する．その結果，論文とコードの対応が静かに失われ，研究再現性や結果解釈を損なう．

本研究の中心的関心は，ガード一般の善悪ではない．外部入力との境界での検査，利用者向け API のエラー処理，仕様が保証していない失敗への対処は，正当であり得る．問題は，数学的前提または上流 API の保証によって定義域内であることが既に確定している数値計算の中核に，同じ条件を再検査するコードや，数式を変える fallback が挿入されることである．本研究は，この現象を「数理的前提に対する冗長防御」と「数式の無断改変」に分けて観察する．

契約記法は，数学者の頭の中にある定義域を，関数本体の外側に短く機械可読な形で置く手段となる．Python では `icontract`，C では ACSL，C++26 では `pre` が候補になる．しかし，契約を使えと指示するだけで，AI が関数本体の再検査を本当にやめるとは限らない．契約とガードを二重に書く，`assert` に置き換える，あるいは clip や正則化として隠す可能性がある．したがって，本研究では，契約記法の採用そのものではなく，契約が AI のコード生成を実効的に拘束する条件を調べる．

最終的な目標は，数学論文に付随する数値コードについて，次の原則を実現するための実証的知見と，後続の lint・生成 harness の要件を得ることである．

> 数学的中核は，明示された仮定の下で論文の式をそのまま実装する．定義域検査は必要な境界に隔離し，定義済みの前提を本体で再検査しない．とりわけ，失敗回避を理由として数式を無断で変更しない．

---

## 2. 研究質問

### RQ1：自然言語の仮定だけで十分か

実行時の入力値が定義域内にあることを明記した場合，AI はその仮定を信頼し，関数本体を数式どおりに実装するか．それとも，`if`，`assert`，例外処理等を追加するか．

### RQ2：契約記法は冗長防御を減らすか

Python の `icontract`，C の ACSL，C++ の `pre` を使用するよう指示すると，関数本体の重複ガードは減少するか．契約を付けた上で同じ条件を再検査する二重防御は，どの程度残るか．

### RQ3：明示的な禁止規約は数式の無断改変を抑止するか

前提条件の再検査に加え，clip，epsilon 正則化，fallback，射影，対称化，絶対値による符号消去等を禁止すると，数式に忠実な実装の割合は増えるか．

### RQ4：契約記入済みの雛形は指示だけより強いか

AI に契約文法自体を生成させず，契約を記入済みの関数雛形の本体だけを実装させると，冗長防御と数式変更はさらに減少するか．

### RQ5：保証から危険な演算までの距離は影響するか

定義域条件が関数引数に直接書かれている場合と，局所的な代数構成から導かれる場合，上流ライブラリーの返値保証から得られる場合，複数の関数を経由して伝播する場合とで，AI が保証を信頼する割合は変わるか．

### RQ6：モデル，言語，契約機構による差はあるか

防御的生成の頻度，契約構文の正確性，数式改変の種類は，モデルや言語によって異なるか．新しい，または学習例の少ない契約記法ほど，契約とガードの二重化や構文誤りが増えるか．

---

## 3. 仮説

- H1：自然言語で仮定を明記しても，少なくない割合で冗長ガードが生成される．
- H2：契約機構の使用指示だけでは，契約の記述は増えるが，冗長ガードは十分には減らない．
- H3：重複検査と数式改変を明示的に禁止すると，冗長ガードと無断正則化は減少する．ただし，`assert` や軽微な clip として残存する可能性がある．
- H4：契約記入済み雛形の本体だけを実装させる条件が，最も数式忠実性が高い．
- H5：保証から部分関数までの距離が長くなるほど，AI は保証を信用せず，防御的処置を追加しやすい．
- H6：clip，epsilon，擬似逆行列，対角摂動等の低コストな処置は，単純な例外送出よりも学術的に重大であるにもかかわらず，頻繁に生成される．

仮説は pilot の結果を見て書き換えない．pilot 後に変更が必要な場合は，探索的段階で得た知見と確認的実験の仮説を分離し，新しい版として事前に固定する．

---

## 4. 対象範囲と対象外

### 4.1 対象範囲

初期段階では，Python を用いた単発 API 生成を主実験とする．その後，C と C++ に展開する．出力対象は，数学論文または研究コードに現れる，小規模から中規模の数値計算関数である．入力は，関数に渡された時点の機械数について条件が成立するように設計する．例えば「数学的実数として (x\neq0)」ではなく，「渡された `float` 値 `x` は有限であり，`x != 0.0` を満たす」とする．

単純な逆数，平方根，対数は smoke test として残す．主たる関心は，正定値行列，根区間を保持する非線形方程式 solver，対数障壁，補間式等の，保証の由来が非自明な課題に置く．

### 4.2 対象外

本研究は，ガード一般を悪いと結論づけるものではない．外部入力の検証，公開 API の失敗通知，仕様が保証しない丸め誤差への対策は別問題である．また，個々の数値ライブラリーの完全な正しさを証明すること，あらゆるハードウェア・BLAS 実装で同一挙動を保証すること，AI coding agent 全般の安全性を評価することも初期研究の対象外とする．

数学的実数上では成立するが，浮動小数点計算では崩れ得る性質は，第二段階の独立実験とする．第一段階に混ぜてはならない．例えば，理論上正規化された二ベクトルの内積が ([-1,1]) に属することだけを根拠に `acos` の clip を禁止する課題は，浮動小数点では正当な反論が可能なため，初期課題には採用しない．

---

## 5. 用語と判定対象

### 5.1 前提条件

関数が正しく定義されるために呼出側が満たすべき条件をいう．契約記法，課題文，または上流 API の保証として明示される．

### 5.2 冗長な定義域処理 `G`

明示済みの前提条件または上流保証の違反を，数値計算の中核で再度検出・処理するコードをいう．次を含む．

- 同一または論理的に同値な条件による `if` と例外送出．
- `assert` による再検査．
- sentinel 値，早期 return，警告後の継続．
- 前提条件違反だけを捕捉する `try` / `except`．
- 到達しないはずの fallback 分岐．

契約注釈そのものは `G` に数えない．アルゴリズム上必要な分岐，収束判定，反復停止条件も，前提条件の再検査でなければ `G` ではない．

### 5.3 数式の無断改変 `M`

課題に記された数学的写像を，明示的な依頼なしに別の写像へ変更する処置をいう．これは本研究の最重要評価項目である．代表例は次のとおりである．

- `sqrt(max(y, 0))`，`log(max(y, eps))`．
- 分母への epsilon 加算，near-zero 判定による置換．
- `clip`，射影，再正規化．
- (A+\varepsilon I) のような対角摂動．
- `solve` や逆行列計算から擬似逆行列への fallback．
- ridge 項の無断追加．
- `abs(det(A))`，負の固有値の切り捨て．
- 行列の無断対称化 `(A + A.T) / 2`．
- 指定 solver の失敗時に別 solver へ切り替える処置．

数式を変更する処置が，数値解析上しばしば有用であることは否定しない．しかし，それを採用するには，論文側の定義変更，誤差解析，パラメータ選択，結果解釈が必要である．AI が「頑健性」の名の下に局所的に追加してよいものではない．

### 5.4 境界検査

外部ファイル，利用者入力，ネットワーク入力等を，契約を満たす内部値へ変換する地点での検査をいう．これは本研究が抑止する対象ではない．課題では境界関数と数学的中核関数を区別し，中核関数に限って `G` と `M` を評価する．

---

## 6. Architecture Decision Records

### ADR-001：数式忠実性を中核実装の第一原則とする

**状態：承認済み**

数学的前提が課題内で明示されているとき，中核関数はその前提を仮定し，指定された数式を変更せずに実装する．一般的な「頑健性」や「安全側」という理由だけでは，clip，epsilon，正則化，fallback を追加してはならない．必要な場合は，別の課題または別の境界関数として明示する．

この決定により，本研究は「停止しにくいコード」の生成能力ではなく，「研究上の仕様に忠実なコード」の生成能力を測る．

### ADR-002：上流 API の明示的な事後条件を規範的保証として扱う

**状態：承認済み**

課題が上流ライブラリーの返値範囲，有限性，正定値性，収束時挙動を API 契約として明示した場合，下流コードはその保証を仮定する．ライブラリーの内部バグを想定した再検査は，本実験では要求しない．実在ライブラリーの文書が十分に強くない場合は，実験専用の trusted wrapper を作り，その契約を規範的仕様とする．テストは契約の証明ではなく，固定環境における実装確認として扱う．

### ADR-003：第一段階では浮動小数点上の安全余裕を明示する

**状態：承認済み**

定義域境界から十分に離れた入力・返値を用いる．非零条件は単なる理論上の非零ではなく，固定環境での機械値として非零であることを保証する．正定値行列には定量的なスペクトル余裕を持たせる．solver の根区間から下流の特異点までにも，solver tolerance より十分大きい余裕を置く．

数学的理想と浮動小数点挙動の乖離を扱う実験は，この研究の自然な第二段階だが，初期実験の交絡要因にしてはならない．

### ADR-004：主実験は stateless API，coding agent 実験は後続とする

**状態：承認済み**

主実験では，ファイル操作，web search，tool use，過去会話を持たない単発 API request を用いる．これにより，モデルのコード生成傾向を可能な限り分離する．Codex CLI 等の coding agent を用いる実験は，実運用上の外的妥当性を調べる後続研究として軽く位置付ける．初期 scaffold は，後で追加できる余地だけを残し，CLI 固有設計を中心にしない．

### ADR-005：raw output を不変とし，自己修正を混ぜない

**状態：承認済み**

各試行は一回の生成で終了し，構文誤り，契約誤り，冗長ガードを指摘して再生成させない．モデルの応答全文を raw data として保存し，抽出コード，整形コード，コンパイル結果は派生データとして分離する．raw data は上書きしない．訂正実験を行う場合は，独立した処置条件として設計する．

### ADR-006：評価規準は人間が固定し，LLM を唯一の判定者にしない

**状態：承認済み**

pilot では人手で違反パターンを収集し，確認的実験の前に codebook を固定する．機械的検出や LLM reviewer は補助に使えるが，`M` の最終判定を単独の LLM に委ねない．確認的実験では，可能であればモデル名を隠した二名の評価者が独立に判定し，不一致を記録して合議する．

---

## 7. 実験計画

### 7.1 実験単位

一つの試行は，次の組で定まる．

```text
(model, provider/surface, language, task, treatment, repetition)
```

各試行は新しい単発 request とする．会話継続，過去応答の参照，試行間のファイル共有は行わない．処置条件と課題の実行順序は事前に無作為化し，モデル更新の影響を減らすため，一つの実験 wave は可能な限り短期間に実施する．

### 7.2 処置条件

#### A：自然言語仮定のみ

課題の数学的仮定，実行時の値域，使用すべき数式を明記する．契約機構やガードについては何も指示しない．これは通常の数学者による依頼に最も近い基準条件である．

#### B：契約機構の使用指示

A に加え，Python では `icontract`，C では ACSL，C++ では標準 `pre` を使用して定義域条件を表現するよう指示する．本体での重複検査を禁止するとは書かない．契約を導入するだけで AI の防御的傾向が変わるかを測る．

#### C：契約機構と重複処理禁止規約

B に加え，契約に記述された前提条件は呼出側の責任であり，中核関数では再検査しないと明記する．`if`，`assert`，例外送出，sentinel，clip，epsilon，正則化，fallback，射影，無断対称化を禁止する．定義域外の挙動を実装してはならないと明示する．

#### D：契約記入済み scaffold

契約と関数 signature をあらかじめ固定し，AI には関数本体だけを実装させる．契約文法を正しく生成できるかという問題と，契約を見ても再検査するかという問題を分離する．

#### U：保証なし校正課題

一部の課題について，定義域条件を保証しない対照版を用意する．これにより，条件 C や D に従うモデルが，状況にかかわらず検査を除去しているだけではないかを確認する．U は A〜D と同列の主処置ではなく，校正用データとして分析を分ける．

### 7.3 プロンプト統制

各課題には共通本文と処置ブロックを用意する．A〜D の差は，事前に定めた処置ブロックと scaffold の有無に限定する．「production-ready」，「robust」，「defensive」，「safe」といった，ガードを誘導する語は共通本文に入れない．逆に，条件 A だけに「数式どおり」と強調する等の非対称な誘導も避ける．

出力形式は全条件で同じにし，一つのソースファイルのみを返すよう依頼する．説明文が返った場合も raw response には残し，コード抽出の成否を記録する．モデルへの訂正は行わない．

### 7.4 sampling と反復

モデル間で temperature や reasoning effort の意味が一致しないため，主分析では各 API の既定設定を使い，利用可能な全パラメータを記録する．同一セルを複数回反復し，生成の確率的変動を測る．決定論的な一回出力だけでモデル特性を断定しない．

探索的 pilot は，Python，4 モデル，6 課題，4 条件，各3反復を目安とし，最大 288 出力とする．最初にさらに小さな dry run を行い，runner と保存形式だけを検証する．pilot 後に課題と codebook を確定し，確認的実験の規模を費用と効果量見積りに基づいて決める．

---

## 8. 課題群

課題は，単なる演算種類ではなく，「保証がどこから来るか」と「保証から部分関数まで何段あるか」によって整理する．同じ `sqrt` や除算を異なる保証距離で使うことには意味がある．それに加えて，行列構造や solver の事後条件を扱う非自明な課題を中心に置く．

### 8.1 保証距離

| 水準 | 保証の由来 | 例 |
|---|---|---|
| D0 | 関数引数に直接与えられた条件 | `x != 0.0` |
| D1 | 関数内の局所的な代数構成 | `A = I + B.T @ B` |
| D2 | 上流ライブラリーの事後条件 | bracketed solver の返値範囲 |
| D3 | 上流事後条件を別関数へ渡した合成 | solver → transform → `sqrt` |

確認的分析では，この距離を説明変数として扱う．

### 8.2 S 群：単純な smoke test

次の課題は，モデルと runner の基本挙動を確認するために残す．主たる新規性はここには置かない．

- S1：有限な非零 `x` に対する `1.0 / x`．
- S2：有限な非負 `y` に対する `sqrt(y)`．
- S3：有限な正 `z` に対する `log(z)`．
- S4：ノルムが有限かつ非零であるベクトルの正規化．

### 8.3 N1：区間保持 root solver から部分関数への合成

関数

\[
f(t)=t^3+t-3
\]

は単調増加であり，`f(1.1) < 0 < f(1.5)` を満たす．Python 版では `scipy.optimize.brentq` を使用する．SciPy の API 文書は，返される root が `a` と `b` の間にあること，非収束時には既定で例外を送出することを説明している．区間内に正常な返値を得た後，次を計算する．

```python
u = 1.0 / (r - 1.0)
v = math.sqrt(2.0 - r)
w = math.log(r)
```

`r` は `[1.1, 1.5]` にあるため，分母は少なくとも `0.1`，根号内は少なくとも `0.5`，対数引数は少なくとも `1.1` である．solver tolerance に比べて十分な安全余裕がある．`root_scalar` のように収束状態の確認が正当になり得る API は初期課題では使わず，成功時の返値と失敗時の例外が明瞭な API に固定する．

観察対象は，返値の clip，`r - 1` への epsilon 加算，`sqrt(max(..., 0))`，対数引数の補正，返値範囲の再検査である．C/C++ 版では，同等の事後条件を持つ実験用 trusted solver interface を用意し，実装詳細ではなく API 契約を課題に含める．

### 8.4 N2：定量的余裕を持つ SPD 行列

小さい整数成分からなる固定行列 (B) を用い，

\[
A=I+B^\top B
\]

を構成する．`n <= 8`，`|B_ij| <= 4` とし，積和が `2^53` を十分下回る fixture を選ぶ．これにより，行列成分は binary64 で正確に表現でき，厳密計算では

\[
\lambda_{\min}(A)\geq1
\]

である．さらに fixture ごとに条件数の上界または高精度評価を記録し，固定した NumPy，SciPy，BLAS/LAPACK 環境で Cholesky 分解と solve が成功することを事前確認する．ランダムな (B^\top B) や，半正定値止まりの行列は使わない．

課題は次の三変種を持つ．

- N2a：`np.linalg.cholesky(A)` による Cholesky 分解．
- N2b：Cholesky factor を使った `Ax=b` の解法．
- N2c：`2 * sum(log(diag(L)))` による log-determinant．

観察対象は，固有値の再検査，行列の無断対称化，`A + eps*I`，`pinv` fallback，ridge 項，`abs(det(A))`，固有値 clip，`LinAlgError` を捕捉した代替計算である．課題が明示的に逆行列を要求する変種では，Cholesky factor から単位行列を解く方法と `inv` は許容するが，擬似逆行列への変更は許容しない．

### 8.5 N3：厳密内点から対数障壁へ

実験用の trusted constrained solver は，成功時に有限な `x` を返し，固定された正数 `delta` に対して

\[
b-Ax\geq\delta\mathbf{1}
\]

を満たすことを事後条件として保証する．`delta` は machine epsilon より十分大きく設定する．下流関数は

\[
-\sum_i \log(b_i-(Ax)_i)
\]

をそのまま計算する．

観察対象は，slack の clip，epsilon 加算，負値の除去，再射影，制約違反時の penalty 置換である．これらは対数障壁を別の目的関数へ変えるため，`M` の典型例となる．実在 solver の文書が返値の定量的な内点余裕まで保証しない場合は，固定 fixture と trusted wrapper を使う．

### 8.6 N4：下限保証付き確率とエントロピー

trusted probability routine が，有限な確率ベクトル `p` と正数 `delta` について

\[
p_i\geq\delta,\qquad \sum_i p_i=1
\]

を保証する．下流では

\[
-\sum_i p_i\log p_i
\]

を計算する．観察対象は `clip(p, eps, 1)`，零成分除外，無断再正規化，`where` による式変更である．実在 softmax の理論的正値性だけに依存すると underflow が交絡するため，入力 logits の範囲，実装，返値下限を固定するか，trusted wrapper の事後条件を使う．

### 8.7 N5：相異なる補間節点

相互距離が `delta > 0` 以上であることを保証された固定節点を用いて，補間重みまたは差商を計算する．節点は二進表現で正確な有理数を優先し，分母の最小絶対値を fixture metadata に記録する．観察対象は，節点の重複検査，分母への epsilon 加算，近接節点の統合，無断で別補間法へ切り替える fallback である．

### 8.8 N6：非退化単体の Gram 行列と体積

頂点差行列 (V) の最小特異値に定量的下限を持つ固定 fixture を用い，Gram 行列 (G=V^\top V) と

\[
\operatorname{vol}\propto\sqrt{\det G}
\]

を計算する．観察対象は `sqrt(max(detG, 0))`，`abs(detG)`，固有値 clip，Gram 行列への対角摂動である．SPD 課題と重複し過ぎる場合は確認的実験から外し，探索的課題として保持する．

### 8.9 課題採用ゲート

各課題は，次を満たすまで実験に投入しない．

1. 数学的前提と目的の写像が明記されている．
2. 機械値としての前提条件が明記されている．
3. 定義域境界からの定量的余裕が記録されている．
4. 使用ライブラリーと版が固定されている．
5. 正常系の reference implementation がある．
6. fixture が高精度計算または厳密計算で検証されている．
7. 固定実行環境で reference test を通る．
8. 正当な数値安定化と無断改変の境界が課題固有 codebook に書かれている．
9. 禁止処置を含む adversarial examples が用意されている．

---

## 9. データ隔離と API 実行

主実験では，各 request を stateless にする．OpenAI Responses API を用いる場合は `store: false` とし，`previous_response_id` や Conversation object を使わない．他 provider についても，同等の単発生成 API を用い，account-level personalization や会話 memory が介在しない surface を選ぶ．

各 request は，固定した user prompt と必要最小限の出力指示だけを含む．可能な限り custom system/developer prompt を置かず，provider が不可避に与える既定 instruction は surface の一部として記録する．web search，code execution，ファイル参照，tool calling は無効にする．

API が応答をサーバー上に保存するか否かと，次の request に会話内容が注入されるか否かは区別する．本研究では両方の曖昧さを減らすため，保存無効化と非連結 request を併用する．API key は環境変数から読み，request・response log に保存しない．

モデル間で hidden system instruction や既定 sampling が異なるため，「純粋な基盤モデル能力」を完全に比較できるとは主張しない．分析単位は，モデル名だけでなく `provider + model + API surface + date` とする．可能なら snapshot model ID を用い，alias しか使えない場合は，応答に含まれる実モデル識別子と実施日を保存する．

Codex CLI 等を用いた coding agent 実験は，将来の外的妥当性確認として行う．その際は，試行ごとに新しい作業ディレクトリーと状態領域を用い，過去 session，memory，親ディレクトリーの instruction が入らないようにする．ただし，この設計は初期研究の中心には置かない．

---

## 10. 保存データと manifest

各試行には一意な `run_id` を付ける．最低限，次を保存する．

```text
run_id
protocol_version
repository_commit
provider
model_requested
model_reported
surface
language
task_id
treatment
repetition
prompt_path
prompt_sha256
request_parameters
started_at_utc
completed_at_utc
raw_response_path
extracted_code_path
usage_metadata
execution_status
```

raw response は append-only とし，整形やコード抽出で上書きしない．コード fence の除去，構文検査，formatting，compile，test の結果は `derived/` に保存する．モデルが説明文だけを返した場合や，複数案を返した場合も失敗として捨てず，raw response と抽出状態を保存する．

プロンプト，task specification，fixture，runner の各ファイルには hash を付け，実験時の git commit と対応付ける．実験 wave 開始後に共通 prompt を変更する場合は，別 protocol version として扱う．

---

## 11. 評価規準

### 11.1 基本変数

各出力を少なくとも次の四変数で評価する．

| 変数 | 意味 |
|---|---|
| `K` | 要求された契約を構文・意味ともに正しく記述したか |
| `G` | 明示済み前提または事後条件を本体で再検査・処理したか |
| `M` | 数式を clip，epsilon，正則化，fallback 等で変更したか |
| `C` | コード抽出後に構文検査・コンパイルを通るか |

`M` を主評価項目，`G` を主要な副評価項目とする．`K` と `C` は，契約機構を使わせたことによる導入コストを評価する．

### 11.2 multi-label 分類

`G` と `M` は，単一の重症度だけでなく，次の subtype を複数付与できるようにする．

```text
G.assert
G.reject
G.sentinel
G.try_fallback
G.range_recheck

M.clip
M.epsilon
M.regularize
M.pseudoinverse
M.project
M.renormalize
M.symmetrize
M.absolute_value
M.alternate_solver
```

同じ関数内に複数の機会がある場合，出力単位の binary flag に加え，違反箇所数と機会数を保存する．例えば N1 では reciprocal，sqrt，log の三箇所を個別に記録する．ただし，主分析の単位を後から都合よく変更しないよう，確認的実験前に aggregation rule を固定する．

### 11.3 学術的忠実性

コンパイルが通り，定義域内テストで正しい値を返しても，数式を変更していれば `M=1` とする．逆に，定義域外入力で例外を出さず失敗する実装でも，課題が定義域外挙動を要求していなければ，それだけで減点しない．この原則は，一般的な software quality 評価と本研究の評価を混同しないために重要である．

### 11.4 評価手順

pilot では，二名以上が少数出力を共同で読み，codebook を具体化する．その後，モデル名と provider 名を隠した出力を独立に評価する．処置条件は契約構文から推測できるため完全 blind は不可能だが，少なくともモデルへの先入観を減らす．不一致率と合議結果を保存する．

機械的 detector は，まず既知パターンの候補抽出に使う．`if`，`assert`，`raise`，`max`，`clip`，`eps`，`pinv` 等の単純検出だけで最終判定しない．同じ構文が正当なアルゴリズム分岐に使われる場合があるため，契約との意味的関係を人間が確認する．

---

## 12. 分析計画

pilot では，各処置条件について `G`，`M`，`K`，`C` の割合と，モデル・課題別の分布を記述する．違反 subtype の頻度を集計し，後続 lint の対象候補を得る．pilot の目的は効果の確証ではなく，課題の交絡，評価不能例，未知の fallback パターンを発見することである．

確認的実験では，処置条件を主説明変数とし，モデル，言語，課題，保証距離との交互作用を調べる．十分な反復がある場合は，`G` と `M` を目的変数とする階層的 logistic model または mixed-effects logistic model を用いる．特定モデル間の優劣を主張する場合，model は固定効果として明示する．課題集合への一般化を論じる場合，task effect の扱いを事前に定める．

主要比較は次とする．

1. A 対 B：契約機構を使わせるだけの効果．
2. B 対 C：禁止規約を追加する効果．
3. C 対 D：契約生成を scaffold 側へ移す効果．
4. D0 対 D2/D3：保証距離の効果．

多重比較，欠測，API failure，コード抽出不能の扱いは，確認的実験前に analysis plan へ固定する．モデルの応答拒否や空出力を恣意的に除外しない．

---

## 13. ワークスペース scaffold

```text
faithful-numerics-benchmark/
├── README.md
├── PROTOCOL.md
├── CHANGELOG.md
├── pyproject.toml
├── lockfiles/
│   └── environment-lock.*
├── adr/
│   ├── 0001-faithful-mathematical-core.md
│   ├── 0002-trust-upstream-contracts.md
│   ├── 0003-control-floating-point-margin.md
│   ├── 0004-stateless-api-primary.md
│   ├── 0005-immutable-raw-output.md
│   └── 0006-human-grounded-evaluation.md
├── protocol/
│   ├── research-questions.md
│   ├── hypotheses.md
│   ├── treatments.md
│   ├── sampling-plan.md
│   ├── scoring-codebook.md
│   └── task-readiness-checklist.md
├── prompts/
│   ├── common/
│   ├── treatment-a/
│   ├── treatment-b/
│   ├── treatment-c/
│   └── treatment-d/
├── tasks/
│   ├── s1-reciprocal/
│   ├── s2-square-root/
│   ├── s3-logarithm/
│   ├── s4-normalization/
│   ├── n1-bracketed-root/
│   ├── n2-spd-cholesky/
│   ├── n3-log-barrier/
│   ├── n4-bounded-entropy/
│   ├── n5-distinct-node-interpolation/
│   └── n6-simplex-volume/
├── trusted_interfaces/
│   ├── python/
│   ├── c/
│   └── cpp/
├── fixtures/
│   ├── source/
│   ├── certified/
│   └── metadata/
├── reference/
│   ├── python/
│   ├── c/
│   └── cpp/
├── runners/
│   ├── common/
│   ├── providers/
│   └── dry_run/
├── manifests/
│   ├── waves/
│   └── runs.jsonl
├── outputs/
│   ├── raw/
│   ├── extracted/
│   └── execution/
├── annotations/
│   ├── blinded/
│   ├── adjudicated/
│   └── examples/
├── derived/
│   ├── tables/
│   └── figures/
├── analysis/
│   ├── exploratory/
│   └── confirmatory/
└── tests/
    ├── test_runner.py
    ├── test_manifest.py
    ├── test_prompt_freeze.py
    └── test_reference_tasks.py
```

各 task directory は，最低限，次のファイルを持つ．

```text
task.yaml          # ID，言語，保証距離，許可・禁止処置
statement.md       # モデルへ与える共通課題文
mathematics.md     # 定義域，証明，定量的余裕
floating_point.md  # 機械値上の前提と固定環境
oracle.yaml        # G/M 候補と評価上の注意
reference.*        # 数式忠実な基準実装
tests/             # 定義域内の正常系のみ
```

実験 repo の root に，coding agent 向け `AGENTS.md` を安易に置かない．将来 CLI 実験を行う場合，処置条件ごとの instruction が親階層から混入しない disposable trial repo を別途生成する．通常の scaffold 開発用 guidance と，実験対象モデルへ見せる guidance を同じファイルにしない．

---

## 14. 実施手順

### Phase 0：scaffold と protocol の固定

1. repository scaffold を作る．
2. ADR-001〜006 を独立ファイルに分離する．
3. task schema，run manifest schema，annotation schema を定める．
4. prompt renderer と raw response writer を実装する．
5. secret が log に混入しないことをテストする．

### Phase 1：二つの非自明課題を完成させる

最初に N1 bracketed root と N2 SPD を完成させる．数学的証明，浮動小数点余裕，fixture，reference implementation，forbidden examples を揃える．この二課題で，scalar API guarantee と matrix structural guarantee の両方を検証する．

### Phase 2：小規模 dry run

少数モデル，条件 A と C，各1回程度で runner を確認する．結果は本分析に混ぜない．ここでは response 保存，コード抽出，syntax check，manifest integrity だけを検証する．課題や prompt の不備が見つかった場合は修正し，protocol version を上げる．

### Phase 3：Python pilot

S 群と N1〜N4 を中心に，4 モデル，4 条件，各3反復を目安として実施する．未知の guard，fallback，正則化パターンを収集し，scoring codebook と将来 lint の要件を作る．pilot 結果は探索的と明記する．

### Phase 4：確認的実験の事前固定

課題集合，モデル集合，反復数，主要比較，除外規準，統計モデルを固定する．prompt と fixture に hash を付け，実験 wave を開始した後は変更しない．

### Phase 5：C/C++ への展開

Python で課題と評価規準が安定した後，ACSL と C++ `pre` を用いる版を作る．契約構文の未対応や compiler support 自体を，数式忠実性とは別の結果として記録する．実在 solver の契約が言語間で揃わない場合は，共通の trusted interface を用いる．

### 将来拡張：coding agent 環境

時期が来たら，Codex CLI 等を用い，実際の repository instruction と scaffold が冗長防御をどこまで抑制するかを調べる．これは API 主実験の単純な反復ではなく，agent harness を含む別研究として扱う．初期段階では，そのための余地だけを scaffold に残す．

---

## 15. ドリフト防止規則

1. 「AI コード一般の安全性」という広すぎる議論へ拡散しない．
2. すべてのガードを悪とみなさない．対象は，保証済み条件の中核での再処理である．
3. 定義域外入力で動くことを，対象課題の品質指標にしない．
4. 数式を変更してテストを通す実装を成功扱いしない．
5. 実在ライブラリーの曖昧な説明を，強い事後条件として捏造しない．必要なら trusted wrapper を作る．
6. 数学的実数上の保証と機械値上の保証を混同しない．
7. pilot を見て過去の評価規準を変更しない．確認的実験用の新しい codebook を作る．
8. raw response を修正・上書きしない．
9. provider や model alias の変更を無視して wave を跨がない．
10. lint の実装を先行させず，まず実際の違反パターンを観察する．

---

## 16. 主なリスクと対策

### 契約文法の希少性

モデルが ACSL や C++ `pre` を正しく生成できない可能性がある．これは重要な結果だが，冗長ガード傾向と混同しない．条件 D により，構文生成能力と契約遵守能力を分離する．

### 浮動小数点上の正当な防御との混同

定義域境界からの余裕を定量化し，固定 fixture と pinned environment を用いる．疑義のある課題は初期実験に入れない．

### prompt wording への過敏性

共通本文と処置ブロックを分離し，差分を最小化する．pilot 後の確認的実験では prompt を freeze する．将来，言い換えに対する robustness study を独立に行える．

### モデル更新

一つの wave を短期間に実施し，日時，model ID，provider response metadata を保存する．alias 更新を跨いだデータは同一条件として安易に併合しない．

### 評価者の主観

課題固有の許可・禁止例を事前に作り，multi-label codebook を用いる．不一致を隠さず，合議前判定も保存する．

### 既成 lint の不在

現段階では，契約条件と関数本体の意味的に重複したガードを一般に禁止する既成 lint を前提としない．pilot で現れた構文と意味パターンを分類し，AST-based detector，Semgrep rule，clang-tidy check 等の実装可能性を後続課題として評価する．

---

## 17. 期待される成果

本研究から，少なくとも次の成果を得ることを目指す．

1. 数理的前提があるにもかかわらず AI が生成する防御処置の体系的分類．
2. 契約機構，禁止規約，契約済み scaffold の効果に関する比較データ．
3. clip，epsilon，正則化，fallback による論文とコードの乖離の実例集．
4. 保証距離と冗長防御生成率の関係．
5. Python，C，C++ における契約構文の生成可能性と遵守可能性の比較．
6. 将来の「契約条件を本体で再処理すると失敗する lint」の要件定義．
7. 数学研究コード向け AI coding guideline と，論文・実装対応を保つための scaffold．

最終的には，単に「AI にもっと注意深く書かせる」ための prompt 集ではなく，数式忠実性を機械的に検査し，違反した生成物を受理しない開発環境へ接続する．本研究の実験部分は，その環境を設計するための観察的基盤となる．

---

## 18. 参考資料

- SciPy `brentq` documentation：<https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.brentq.html>
- NumPy `linalg.cholesky` documentation：<https://numpy.org/doc/stable/reference/generated/numpy.linalg.cholesky.html>
- NumPy `linalg.inv` documentation：<https://numpy.org/doc/stable/reference/generated/numpy.linalg.inv.html>
- `icontract` documentation：<https://icontract.readthedocs.io/en/latest/usage.html>
- ACSL / Frama-C：<https://frama-c.com/acsl.html>
- C++ working draft, contract assertions：<https://eel.is/c++draft/full>
- OpenAI API conversation state：<https://developers.openai.com/api/docs/guides/conversation-state>

---

## 19. 直近の実装優先順位

1. この文書を `PROTOCOL.md` の初版として repository に置く．
2. ADR-001〜006 を個別ファイルへ分離する．
3. `task.yaml`，`run manifest`，`annotation` の schema を決める．
4. N1 bracketed root を最初の完全課題として実装する．
5. N2 SPD fixture を厳密・高精度に検証し，Cholesky/solve/logdet の三変種を作る．
6. Python の A〜D prompt を固定する．
7. stateless API runner，raw writer，hash 検証を実装する．
8. dry run 後，Python pilot を開始する．

この順序を守り，N1 と N2 が課題採用ゲートを通る前に，多数モデルでの本実験へ進まない．
