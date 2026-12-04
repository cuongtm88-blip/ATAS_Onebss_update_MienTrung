from __future__ import annotations

import asyncio
from types import SimpleNamespace

from playwright.async_api import async_playwright

from ats_onebss.browser import OneBSSClient, _click_dialog_action


def test_save_and_send_actions_wait_for_overlay_and_popup_rerender() -> None:
    async def run() -> None:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 400, "height": 300})
            external_requests: list[str] = []
            page.on("request", lambda request: external_requests.append(request.url))
            await page.set_content(
                """
                <style>
                  body { margin: 0; }
                  [role=dialog] { height: 1800px; position: relative; }
                  .actions { position: absolute; top: 1500px; }
                  #overlay.show {
                    display: block; position: fixed; inset: 0; z-index: 99;
                    background: rgba(0, 0, 0, .2);
                  }
                  #overlay { display: none; }
                  .hidden { display: none; }
                  #confirmation {
                    position: fixed; top: 100px; left: 100px; z-index: 200;
                    background: white;
                  }
                </style>
                <div role="dialog" aria-hidden="true" style="display:none">
                  Giao phiếu nhân viên <a id="stale-save">Ghi lại</a>
                </div>
                <div id="assignment" role="dialog">
                  <h2>Giao phiếu nhân viên</h2>
                  <div class="actions"><a id="save">Ghi lại</a></div>
                </div>
                <div id="overlay" class="overlay-common"></div>
                <script>
                  window.events = [];
                  window.bindSms = dialog => {
                    dialog.querySelector('#sms').addEventListener('click', () => {
                      window.events.push('sms');
                      window.smsAt = performance.now();
                      const confirmation = document.createElement('div');
                      confirmation.id = 'confirmation';
                      confirmation.className = 'el-message-box__wrapper';
                      confirmation.innerHTML = '<span>Bạn có chắc chắn gửi SMS</span>' +
                        '<button id="ok">OK</button>';
                      confirmation.querySelector('#ok').addEventListener('click', () => {
                        window.events.push('confirm');
                        confirmation.classList.add('hidden');
                      });
                      document.body.append(confirmation);
                    });
                  };
                  document.querySelector('#save').addEventListener('click', () => {
                    window.events.push('save');
                    window.savedAt = performance.now();
                    const overlay = document.querySelector('#overlay');
                    overlay.style.display = 'block';
                    overlay.classList.add('show');
                    setTimeout(() => {
                      const next = document.createElement('div');
                      next.id = 'assignment';
                      next.setAttribute('role', 'dialog');
                      next.innerHTML = '<h2>Giao phiếu nhân viên</h2>' +
                        '<div class="actions"><a id="sms">Gửi SMS</a></div>';
                      document.querySelector('#assignment').replaceWith(next);
                      window.rerenderedAt = performance.now();
                      window.bindSms(next);
                    }, 150);
                    setTimeout(() => {
                      overlay.classList.remove('show');
                      overlay.style.display = 'none';
                    }, 1000);
                  });
                </script>
                """
            )

            initial = await page.locator("#save").bounding_box()
            assert initial is not None and initial["y"] > 300
            client = object.__new__(OneBSSClient)
            client.page = page
            client.session = SimpleNamespace(
                config=SimpleNamespace(timeout_ms=5_000)
            )

            await client._save_and_send_sms()

            result = await page.evaluate(
                """() => ({events, savedAt, rerenderedAt, smsAt,
                           url: location.href})"""
            )
            assert result["events"] == ["save", "sms", "confirm"]
            assert result["savedAt"] < result["rerenderedAt"] < result["smsAt"]
            assert result["smsAt"] - result["savedAt"] >= 950
            assert result["url"] == "about:blank"
            assert external_requests == []
            await browser.close()

    asyncio.run(run())


def test_dialog_action_rejects_ambiguous_visible_links() -> None:
    async def run() -> None:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.set_content(
                """
                <div role="dialog">
                  <h2>Giao phiếu nhân viên</h2>
                  <a id="first">Ghi lại</a>
                  <a id="second">Ghi lại</a>
                </div>
                """
            )

            try:
                await _click_dialog_action(page, "Ghi lại", timeout_ms=1_000)
            except RuntimeError as error:
                assert "nhiều nút" in str(error)
            else:
                raise AssertionError("Expected ambiguous dialog actions to be rejected")

            await browser.close()

    asyncio.run(run())
