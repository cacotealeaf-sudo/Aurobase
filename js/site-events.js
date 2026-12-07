/* 網站轉換事件：推到 GTM 的 dataLayer，由 GTM 轉成 GA4 事件。
 * 本檔只負責「發生了什麼」；要在 GA4 看到，GTM 需為下列事件名稱各設一個「自訂事件」觸發條件與 GA4 事件代碼。
 *   inquiry_open     打開諮詢表單（form_location：哪一頁；cta：哪一顆按鈕） ← js/inquiry-modal.js 發送
 *   generate_lead    送出諮詢表單（consultation_type：勾選的類型）   ← js/qform.js 發送
 *   search           站內搜尋（search_term、result_count；0 筆就是找不到的需求） ← js/site-search.js 發送
 *   contact_click    點電話或 Email（method：phone / email）
 *   outbound_click   點到其他網站（link_url）
 *   file_download    下載 PDF 等檔案（file_name）
 * 不送姓名、Email、電話等表單內容。
 *
 * 直接送 GA4：2026-12-07 查 GTM 已發布的版本 14，上列事件仍沒有觸發條件，GA4 收不到。
 * 所以本檔在正式網域另以 gtag 直接送到 GA4（send_page_view:false，不會多算瀏覽）。
 * 日後若在 GTM 替這些事件加了 GA4 事件代碼，要把 GA_ID 改成 null，否則同一個事件會算兩次。 */
(function () {
  window.dataLayer = window.dataLayer || [];
  var GA_ID = /(^|\.)aurobase\.com$/.test(location.hostname) ? 'G-5ENB94SQ7C' : null;   // 本機預覽不送
  var gtag = function () { window.dataLayer.push(arguments); };
  if (GA_ID) {
    gtag('js', new Date());
    gtag('config', GA_ID, { send_page_view: false });
    var tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(tag);
  }

  window.auroTrack = function (event, params) {
    var o = { event: event, page_title: document.title.split('｜')[0].trim() };
    for (var k in params) if (Object.prototype.hasOwnProperty.call(params, k)) o[k] = params[k];
    // 先複製參數再推 dataLayer：GTM 會在推進去的物件上加 gtm.uniqueEventId，不要一起送到 GA4
    var p = { send_to: GA_ID };
    for (var j in o) if (j !== 'event') p[j] = o[j];
    window.dataLayer.push(o);
    if (GA_ID) gtag('event', event, p);
  };

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (/^tel:/i.test(href)) return window.auroTrack('contact_click', { method: 'phone' });
    if (/^mailto:/i.test(href)) return window.auroTrack('contact_click', { method: 'email' });
    if (/\.(pdf|docx?|xlsx?|pptx?|zip)(\?|#|$)/i.test(href)) {
      return window.auroTrack('file_download', { file_name: href.split('/').pop().split(/[?#]/)[0] });
    }
    if (a.host && a.host !== location.host && /^https?:$/.test(a.protocol)) {
      window.auroTrack('outbound_click', { link_url: a.href });
    }
  }, true);
})();
