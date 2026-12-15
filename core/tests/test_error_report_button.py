# -*- coding: utf-8 -*-
"""«오류 보고하기»를 누르면 그 자리에서 보고 칸이 열려야 한다 (2026-12-15 연구자 보고).

예전에는 화면 맨 아래 칸만 펼쳐져, 위쪽에서 누른 사람에게는 아무 일도 없는 것처럼 보였다.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import unittest
from pathlib import Path
from unittest import mock

import config as cfg
import llm_providers as llm
from services import bugreport

APP = Path(__file__).resolve().parents[1] / "pipeline_app.py"


class ErrorReportButton(unittest.TestCase):
    def setUp(self):
        self.log = Path(cfg.LOG_FILE)
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.before = self.log.read_bytes() if self.log.exists() else None
        self.log.write_text("[2026-12-15 16:56:01] ERROR: 번역 실패 [codex] 첫 줄\nERROR: 시각 없는 둘째 줄\n", encoding="utf-8")
        self.seen = llm.get_pref("bug_seen_stamp", None)
        llm.set_pref("bug_seen_stamp", "2026-01-01 00:00:00")

    def tearDown(self):
        self.log.write_bytes(self.before) if self.before is not None else self.log.unlink(missing_ok=True)
        llm.set_pref("bug_seen_stamp", self.seen)

    def test_stamp_of_a_multi_line_error(self):
        self.assertEqual(bugreport.last_error_stamp(), "2026-12-15 16:56:01")

    def test_click_opens_the_panel_right_there(self):
        from streamlit.testing.v1 import AppTest
        with mock.patch.object(bugreport, "reveal"), mock.patch.object(bugreport, "open_mail", return_value=True) as mail, \
             mock.patch("services.updater.check_for_update", return_value=None):
            at = AppTest.from_file(str(APP), default_timeout=90)
            at.session_state["active_view"] = "settings"
            at.run()
            self.assertFalse(at.exception)
            at.button(key="err_notice_report").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(len([b for b in at.button if b.key == "settings_bug_send"]), 1)
            self.assertFalse([b for b in at.button if b.key == "err_notice_report"])
            at.text_area(key="settings_bug_note").input("설명").run()       # 글을 써도 칸이 닫히지 않는다
            at.button(key="settings_bug_send").click().run()
            self.assertFalse(at.exception)
            mail.assert_called_once()
            self.assertTrue(list((Path(cfg.LOG_DIR) / "reports").glob("*.zip")))
            at.button(key="err_report_close").click().run()
            self.assertFalse([b for b in at.button if b.key in ("err_report_close", "err_notice_report")])


if __name__ == "__main__":
    unittest.main()
