"""PDF 驗證表：地端 LLM 閘道 POC 驗證表（網站訪客留 Email 後下載）。

內容不另寫：10 項確認重點與驗證方法匯入 llm_gateway_guide.py，和網頁同一份來源，改指引頁內容後重跑本檔即同步。
「Forge 的對應做法」只寫 nexus-forge.html 與 security.html 已公開的內容。版型用 company-report skill（奧洛母版）。

    python3 tools/guides/llm_gateway_poc.py        # 輸出 downloads/llm-gateway-poc-worksheet.pdf（要在沙箱外跑）
"""
import os, re, sys, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm_gateway_guide as G
from fsc_checklist import SKILL, FONTS, render_pdf, plain
from guidekit import ROOT

WORK = os.path.join(ROOT, 'tools', 'guides', 'fsc-checklist')   # 已在 .gitignore
OUT = os.path.join(ROOT, 'downloads', 'llm-gateway-poc-worksheet.pdf')
VERSION, DATE = 'v1.0', '2026 年 12 月 7 日'
TITLE = '地端 LLM 閘道 POC 驗證表'

# 第 n 項（1 起算）→ Forge 的做法；出處：nexus-forge.html、security.html
FORGE = {
    1: '推論前做權限與政策檢查，不符合的請求不會送到模型。',
    2: '含個資的提示只能送往地端模型。',
    3: '模型的回覆也經政策檢查。',
    4: '支援地端 Ollama、OpenAI 相容服務（如 vLLM）與 Anthropic，可限定只用地端模型。',
    5: '以 OpenAI 相容 API 提供服務。',
    6: '知識庫與段落可設定密級；撤銷權限在下一次檢索就生效，不靠快取過期。',
    7: '雜湊鏈稽核帳；可匯出證據包，在離線環境重算雜湊驗證。',
    8: '平台內部模組與外部 MCP 伺服器的工具呼叫，都先經政策決策，並寫入稽核帳。',
    9: '可部署於公有雲的台灣區域、企業自有機房或隔離網路，三種方式使用同一套權限、模型路由與稽核軌跡。',
    10: '跨租戶一律拒絕；資料庫列級安全（RLS）做租戶隔離。與既有身分系統的整合方式於需求訪談時確認。',
}

RESULT = '<span class="cb">通過</span><br><span class="cb">未通過</span>'


def page():
    must = re.findall(r'<li><b>(.*?)</b>：(.*?)</li>', G.answer)
    lead = plain(re.search(r'<p>(.*?)</p>', G.answer).group(1))
    rows = ''.join(
        '<tr><td class="ref">%02d</td><td><b>%s</b><p class="why">%s</p><p class="how"><b>驗證：</b>%s</p></td>'
        '<td class="st">%s</td><td class="st">%s</td><td></td></tr>'
        % (i, H.escape(t), H.escape(w), H.escape(h), RESULT, RESULT)
        for i, (t, w, h) in enumerate(G.items, 1))
    forge = ''.join('<tr><td class="ref">%02d</td><td>%s</td><td>%s</td></tr>' % (i, H.escape(G.items[i - 1][0]), H.escape(FORGE[i]))
                    for i in range(1, len(G.items) + 1))
    must_html = ''.join('<li><b>%s</b>：%s</li>' % (plain(a), plain(b)) for a, b in must)
    toc = [('s01', '01', '選型先看的三件事'), ('s02', '02', 'POC 前先確定的範圍'), ('s03', '03', '10 項驗證表'),
           ('s04', '04', 'Forge 的對應做法')]
    toc_html = ''.join('<li><span class="num">%s</span><span class="t"><a href="#%s">%s</a></span><span class="pg" data-for="%s"></span></li>'
                       % (n, i, t, i) for i, n, t in toc)

    return f'''<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE} {VERSION}</title>
<meta name="author" content="奧洛股份有限公司">
<link rel="stylesheet" href="{SKILL}/brand/report.css">
<style>
{FONTS}
  html {{ --doc-title: '{TITLE} {VERSION}'; --doc-confidential: '公開文件'; }}
  table.poc td {{ vertical-align: top; }}
  table.poc td.st {{ white-space: nowrap; line-height: 2; }}
  table.poc p.why {{ font-size: 9pt; color: #555; margin: 1.2mm 0 0; }}
  table.poc p.how {{ font-size: 9pt; margin: 1.2mm 0 0; }}
  table.poc tr {{ break-inside: avoid; }}
  p.small {{ font-size: 9pt; line-height: 1.7; color: #555; margin-top: 2mm; }}
</style>
</head>
<body>

<section class="cover">
  <img class="logo" src="{SKILL}/brand/logo.svg" alt="奧洛 Aurobase">
  <div class="doc-kind">// 驗證表　POC WORKSHEET</div>
  <h1>地端 LLM 閘道<br>POC 驗證表</h1>
  <p class="subtitle">導入生成式 AI 前要確認的 10 件事，每一項附驗證步驟；可同時比較兩個方案</p>
  <div class="rule"></div>
  <dl class="meta">
    <dt>適用</dt><dd>要在自有環境導入 AI 的金融、醫療與公部門</dd>
    <dt>文件版本</dt><dd>{VERSION}</dd>
    <dt>發行日期</dt><dd>{DATE}</dd>
    <dt>機密等級</dt><dd>公開文件</dd>
  </dl>
  <div class="band">
    <div class="wordmark">AUROBASE<small>奧洛股份有限公司　·　台北市內湖區洲子街101號2樓　·　+886-2-5568-4688</small></div>
    <div class="conf">PUBLIC</div>
  </div>
</section>

<h2 class="plain">文件資訊</h2>
<table class="kv">
  <tr><th>文件名稱</th><td>{TITLE}</td></tr>
  <tr><th>撰寫單位</th><td>奧洛股份有限公司</td></tr>
  <tr><th>線上版本</th><td>aurobase.com/llm-gateway-guide.html（內容與本驗證表同一來源）</td></tr>
  <tr><th>使用方式</th><td>依第 03 節逐項執行驗證步驟，在方案 A、B 欄勾選結果，右欄記下佐證（畫面截圖、紀錄編號或測試日期）。</td></tr>
  <tr><th>聯絡方式</th><td>+886-2-5568-4688　·　ad@aurocore.com</td></tr>
</table>

<h3>修訂紀錄</h3>
<table class="data">
  <thead><tr><th style="width:16mm">版本</th><th style="width:28mm">日期</th><th>修訂內容</th></tr></thead>
  <tbody><tr><td class="ref">{VERSION}</td><td class="ref">2026-12-07</td><td>首次發行</td></tr></tbody>
</table>

<h2 class="plain" style="margin-top:9mm">目次</h2>
<nav class="toc"><ol>{toc_html}</ol></nav>

<div class="page-break">
<h2 class="sec" id="s01"><span class="num">01</span><span class="t">選型先看的三件事</span></h2>
<p class="lead">{lead}</p>
<p>能接多少種模型是次要的，先確認三件事：</p>
<ul>{must_html}</ul>
<div class="callout">
  <span class="label">本驗證表的定位</span>
  <p>驗證步驟為奧洛建議的做法，貴機構可依自身的資安規範與稽核要求增減。</p>
</div>

<h2 class="sec" id="s02"><span class="num">02</span><span class="t">POC 前先確定的範圍</span></h2>
<p>先從一個部門、一個模型開始，範圍小、結果清楚。動手前把下列三件事寫下來：</p>
<table class="kv">
  <tr><th>要接的模型</th><td></td></tr>
  <tr><th>要開放的部門</th><td></td></tr>
  <tr><th>資料能不能離開機房</th><td><span class="cb">可以</span>　<span class="cb">部分可以</span>　<span class="cb">不可以</span></td></tr>
</table>
</div>

<div class="page-break">
<h2 class="sec" id="s03"><span class="num">03</span><span class="t">10 項驗證表</span></h2>
<table class="data poc"><caption><b>表 1</b>　確認項目、為什麼重要與驗證步驟</caption>
<thead><tr><th style="width:9mm">#</th><th>確認項目與驗證步驟</th><th style="width:20mm">方案 A</th><th style="width:20mm">方案 B</th><th style="width:34mm">佐證</th></tr></thead>
<tbody>{rows}</tbody></table>
</div>

<div class="page-break">
<h2 class="sec" id="s04"><span class="num">04</span><span class="t">Forge 的對應做法</span></h2>
<p>Forge 是 AURO NEXUS 平台的治理化 AI 閘道。下表列出 Forge 對應每一項的做法，內容與 aurobase.com 的 Forge 產品頁相同。</p>
<table class="data"><caption><b>表 2</b>　10 項確認重點與 Forge 的做法</caption>
<thead><tr><th style="width:9mm">#</th><th style="width:58mm">確認項目</th><th>Forge 的做法</th></tr></thead><tbody>{forge}</tbody></table>
<div class="callout brand">
  <span class="label">想在您的環境驗證這 10 項</span>
  <p>告訴我們要接的模型、要開放的部門，以及資料能不能離開機房，業務會安排一場線上簡報或需求訪談，再一起決定 POC 要驗證哪些項目。<br>+886-2-5568-4688　·　ad@aurocore.com　·　aurobase.com/nexus-forge.html</p>
</div>
</div>
</body>
</html>
'''


if __name__ == '__main__':
    render_pdf(page(), WORK, 'llm-gateway-poc-worksheet', OUT)
