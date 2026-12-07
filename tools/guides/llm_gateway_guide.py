"""指南：地端 LLM 閘道選型清單。改完內容跑 python3 tools/guides/llm_gateway_guide.py，再跑 tools/build-module-pages.py（補常見問題與結構化資料，設定在 _pages.json）。"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guidekit import build, section

answer = '''    <div class="gd-answer">
      <p><b>AI 閘道（LLM Gateway）</b>是企業內所有 AI 請求的必經入口：在請求送到模型之前檢查權限與政策，把請求送往經核准的模型，並記錄每一次推論、知識庫查詢與工具呼叫。</p>
      <p><span class="gd-tag">實務建議</span>選型時，能接多少種模型是次要的，先確認三件事：</p>
      <ul>
        <li><b>擋得住</b>：不符合權限或含個資的請求，在送出前就被攔下。</li>
        <li><b>查得到</b>：每一次使用都有紀錄，而且能證明紀錄沒被改過。</li>
        <li><b>搬得走</b>：可放在自有機房或隔離網路，日後更換模型或部署位置不必重做。</li>
      </ul>
    </div>'''

items = [
 ('推論前就檢查權限與政策', '不符合的請求應在送出前被擋下，不能等模型回覆後才記錄。', '用沒有權限的帳號呼叫受限的模型：應被拒絕、模型端收到 0 次請求，並留下一筆拒絕紀錄。'),
 ('含個資的請求自動限定地端模型', '身分證字號、電話、電子郵件或密鑰不應離開企業環境。', '以測試用的假身分證字號送往雲端模型：應被拒絕且雲端端點收到 0 次請求；同一段提示改送地端模型應正常回應。'),
 ('模型的回覆也要檢查', '個資外洩也可能發生在回覆，串流回覆同樣要檢查。', '讓模型回覆一段含個資的內容：使用者看到的應是遮蔽後的結果，並留下紀錄。'),
 ('可限定只用地端模型，並支援多種推論服務', '模型會換代；閘道不應綁定單一模型或廠商。', '設定為只用地端後指定雲端模型，應被拒絕；更換推論服務時，應用程式不需修改。'),
 ('相容既有的 API 呼叫方式', '既有工具與應用程式應能改連線位址就接入，不必重寫。', '挑一個使用 OpenAI 相容 API 的既有應用，只改連線位址，確認功能正常。'),
 ('知識庫權限到段落，撤權立即生效', '同一份文件的不同段落可能有不同密級；人員異動時，權限必須當下失效。', '撤銷某位使用者對一份文件的權限，下一次檢索就應查不到，不需等快取過期。'),
 ('稽核紀錄防竄改、可離線驗證', '稽核人員要能證明紀錄寫入後沒有被修改，而且不必連上系統也能查驗。', '以資料庫管理員身分修改一筆稽核紀錄：應被拒絕，或在驗證時被指出；匯出證據包，在不連網的電腦上重算雜湊。'),
 ('工具呼叫也要經政策檢查並留痕', 'AI Agent 會呼叫內部 API 與 MCP 工具，風險不只在模型本身。', '讓 AI 呼叫一個未授權的工具：應被拒絕並留下紀錄。'),
 ('部署選項與更新方式', '金融、醫療與公部門常需要隔離網路；雲端與地端最好是同一套。', '確認在隔離網路中的安裝與更新方式（例如以離線映像包現場載入），以及搬移到其他環境時要重做哪些設定。'),
 ('與既有身分系統整合、租戶與部門隔離', '權限應沿用企業既有的帳號與群組，跨部門或跨租戶的資料不能互通。', '用 AD／LDAP 或單一登入帳號登入；以 A 部門帳號查詢 B 部門的知識庫，應被拒絕。'),
]
check = '    <div class="gd-check idx-grid">\n' + '\n'.join(
    '      <article class="idx-card gd-card"><h3 class="idx-card-title">%s</h3><p class="gd-sub">為什麼重要</p><ul><li>%s</li></ul><p class="gd-sub">POC 怎麼驗證</p><ul><li>%s</li></ul></article>' % x
    for x in items) + '\n    </div>'

forge = '''    <p class="gd-note">奧洛的 <a href="nexus-forge.html">Forge</a> 是 AURO NEXUS 平台的治理化 AI 閘道，對應做法如下：推論前做權限與政策檢查；含個資的提示只能送往地端模型；回覆也經政策檢查；支援地端 Ollama、OpenAI 相容服務與 Anthropic，並可限定只用地端；以 OpenAI 相容 API 提供服務；知識庫與段落可設定密級，撤權在下一次檢索就生效；雜湊鏈稽核軌跡可匯出證據包離線驗證；工具呼叫先經政策決策並寫入稽核帳。</p>
    <p class="gd-note">Forge 產品頁列有本機實測結果與實機畫面。若要在貴機構環境跑一次上述驗證，可以從一個部門、一個模型開始。</p>
    <p class="gd-note">延伸閱讀：<a href="fsc-ai-guideline.html">金融業運用 AI 指引怎麼落實</a>・<a href="security.html">資安與資料處理</a></p>'''

sections = [
  section('gd-answer', '01', '一段話看懂', 'AI 閘道是什麼、選型先看什麼', answer),
  section('gd-check', '02', '選型清單', '要確認的 10 件事', check),
  # 留 Email 下載本清單的 POC 驗證表（表單由 tools/build-module-pages.py 依 _offers.json 填入）
  '\n  <section class="idx-section idx-wrap gd-offer"><!-- LEAD-OFFER:BEGIN llm-gateway-poc --><!-- LEAD-OFFER:END --></section>\n',
  section('gd-forge', '03', '奧洛的做法', 'Forge 怎麼對應這份清單', forge, more=('nexus-forge.html', 'Forge 產品頁'), last=True),
]
if __name__ == '__main__':
  build('llm-gateway-guide.html',
      '地端 LLM 閘道選型清單｜10 項確認重點｜奧洛 Aurobase',
      '企業導入生成式 AI 時，所有請求應先經過 AI 閘道（LLM Gateway）。本文整理地端 LLM 閘道選型要確認的 10 件事，每一項附 POC 的驗證方法，適用要在自有環境導入 AI 的金融、醫療與公部門。',
      ['LLM Gateway', 'AI 閘道', '地端 LLM', '地端 AI', 'LLM 閘道選型', '企業導入生成式 AI', 'AI 稽核軌跡', '私有化 AI', '奧洛', 'Aurobase'],
      'LLM 閘道選型', ['LLM 閘道', '選型清單<em>.</em>'],
      '導入生成式 AI 前要確認的 10 件事，每項附 POC 驗證方法。',
      '最後更新：2026-11-02',
      sections, ('#gd-check', '看 10 項清單'), ('contact.html', '安排 POC'),
      end=('想在自己的環境驗證這 10 項？',
           '告訴我們要接的模型、要開放的部門，以及資料能不能離開機房。業務會安排一場線上簡報或需求訪談，再一起決定 POC 要驗證哪些項目。',
           '安排 POC'))
  print('ok')
