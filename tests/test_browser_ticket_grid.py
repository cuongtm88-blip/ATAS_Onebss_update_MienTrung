from __future__ import annotations

import asyncio
from decimal import Decimal
from types import SimpleNamespace

import pytest
from playwright.async_api import async_playwright

from ats_onebss.browser import AssignmentPopupError, OneBSSClient
from ats_onebss.models import Assignment, Ticket


GRID = """
<div id="frmGiaoViecVIP">
  <div class="list-actions-top"><a>Giao việc</a></div>
  <div class="e-grid">
    <div class="e-gridheader">
      <span class="e-headertext">Mã giao dịch bán</span>
      <span class="e-headertext">Mã thuê bao bán</span>
      <span class="e-headertext">Tên thuê bao</span>
      <span class="e-headertext">Loại hình</span>
    </div>
    <div class="e-gridcontent">
      <table><tbody id="fixed"></tbody></table>
      <table><tbody id="data"></tbody></table>
    </div>
  </div>
</div>
<style>.overlay-common.show {position:fixed; inset:0; background:white}</style>
<script>
const pairs = [['GD01', 'TB01'], ['GD01', 'TB02'], ['GD03', 'TB03']];
const checked = new Set();
window.clicks = [];
window.wrongPopup = false;
const row = (i, cells) =>
  '<tr class="e-row" aria-rowindex="' + i + '">' + cells + '</tr>';
const td = (name, value) => '<td aria-label="' + value + ' column header ' +
  name + '">' + value + '</td>';
const identity = i => td('Mã giao dịch bán', pairs[i][0]) +
  td('Mã thuê bao bán', pairs[i][1]);
function render() {
  // Reverse the frozen DOM order to require joining by the row key.
  fixed.innerHTML = [2,1,0].map(i => row(i,
    '<td class="column-check-selected"><span></span></td>')).join('');
  data.innerHTML = [0,1,2].map(i => row(i, td('Mã giao dịch bán', pairs[i][0]) +
    td('Tên thuê bao', 'Thuê bao ' + i) + td('Ngày giao', '30/12/2026') +
    td('Mã thuê bao bán', pairs[i][1]) + td('Dịch vụ', 'Internet') +
    td('Loại hình', 'Fiber'))).join('');
  for (const tr of fixed.rows) {
    const i = Number(tr.getAttribute("aria-rowindex"));
    const root = tr.querySelector('span').attachShadow({mode:'open'});
    root.innerHTML = '<input type="checkbox" class="control checkbox">';
    const input = root.querySelector('input');
    input.checked = checked.has(i);
    input.setAttribute('aria-checked', String(input.checked));
    input.addEventListener('click', event => {
      if (!event.isTrusted) throw new Error('Expected real input');
      clicks.push(i);
      if (checked.has(i)) checked.delete(i); else checked.add(i);
      const overlay = document.createElement('div');
      overlay.className = 'overlay-common show';
      document.body.append(overlay);
      setTimeout(() => { render(); overlay.remove(); }, 100);
    });
  }
}
window.seed = indices => { checked.clear(); indices.forEach(i => checked.add(i)); render(); };
document.querySelector('.list-actions-top a').addEventListener('click', () => {
  const dialog = document.createElement('section');
  dialog.setAttribute('role', 'dialog');
  const indices = wrongPopup ? [0,2] : [...checked];
  dialog.innerHTML = 'Giao phiếu nhân viên<div class="e-grid"><div class="e-gridcontent">' +
    '<table><tbody>' + indices.map(i => row(i, identity(i))).join('') +
    '</tbody></table></div></div><div class="e-grid"><input class="vue-treeselect__input">' +
    '</div><a id="save">Ghi lại</a><a id="sms">Gửi SMS</a>';
  dialog.querySelectorAll('a').forEach(a => a.onclick = () => clicks.push(a.id));
  document.body.append(dialog);
});
render();
</script>
"""


@pytest.mark.parametrize(
    ("wanted", "seed", "expected_clicks", "wrong_popup"),
    [([0], [], [0], False), ([0, 1], [0, 2], [2, 1], False),
     ([0, 1], [0, 2], [2, 1], True)],
)
def test_select_and_check_batch(wanted, seed, expected_clicks, wrong_popup) -> None:
    async def run() -> None:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch()
            page = await browser.new_page()
            await page.set_content(GRID)
            await page.evaluate("seed", seed)
            await page.evaluate("value => window.wrongPopup = value", wrong_popup)
            page.set_default_timeout(1_500)
            client = object.__new__(OneBSSClient)
            client.page = page
            client.session = SimpleNamespace(config=SimpleNamespace(timeout_ms=1_500))
            client._ticket_response_payload = None
            tickets = await client.visible_tickets(refresh=False)
            assert [t.subscriber_name for t in tickets] == [
                "Thuê bao 0", "Thuê bao 1", "Thuê bao 2"
            ]
            # The 0.9.73 locator finds no input on this live-shaped fixture.
            assert await page.locator(".e-gridcontent input.e-checkselect").count() == 0
            batch = [tickets[index] for index in wanted]
            if wrong_popup:
                with pytest.raises(AssignmentPopupError, match="không khớp lô"):
                    await client._assign_once([
                        Assignment(ticket, ("Fixture",), Decimal(1), 1)
                        for ticket in batch
                    ])
            else:
                await client._open_assignment(batch)
            assert await page.evaluate("clicks") == expected_clicks
            await browser.close()

    asyncio.run(run())


def test_detail_form_distinguishes_customer_and_subscriber() -> None:
    async def run() -> None:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch()
            page = await browser.new_page()
            await page.set_content(GRID)
            await page.evaluate("""() => {
                const form = document.createElement('div');
                form.innerHTML = [
                    ['Mã GD bán *', 'GD01'], ['Mã TB thi công *', 'TB02'],
                    ['Tên khách hàng', 'Công ty A'], ['Tên thuê bao', 'Chi nhánh B']
                ].map(([label, value]) => '<div class="info-row"><span class="key">' +
                    label + '</span><input value="' + value + '"></div>').join('');
                document.querySelector('#frmGiaoViecVIP').prepend(form);
            }""")
            client = object.__new__(OneBSSClient)
            client.page = page
            assert await client._wait_for_ticket_detail(Ticket("GD01", "TB02", "Fiber"))
            assert await client._detail_value("Tên KH", "Tên khách hàng") == "Công ty A"
            assert await client._detail_value("Tên TB", "Tên thuê bao") == "Chi nhánh B"
            await browser.close()

    asyncio.run(run())
