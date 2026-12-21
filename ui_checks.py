import json


def check(page, exported):
    assert exported["metrics"]["Open"] == 3
    page.get_by_role("button", name="S2 A1 Omitted").click()
    assert "S1 → S2" in page.locator(".glance h2").inner_text()
    assert "Work omitted" in page.locator(".issues").inner_text()
    with page.expect_download() as receipt:
        page.get_by_text("Save handover draft", exact=False).click()
    assert json.loads(receipt.value.path().read_bytes()) == exported["draft"]
    page.get_by_label("Scenario", exact=True).select_option(label="03 Verified close")
    page.get_by_text("No active exceptions").wait_for()
    page.get_by_label("Scenario", exact=True).select_option(label="04 Review intake")
    page.get_by_text("No commitments registered.", exact=False).wait_for()
    page.get_by_text("Bring in ClosureLens review gaps").click()
    page.get_by_label("I verified the tenant").check()
    page.get_by_label("Due", exact=True).fill("2026-12-03T08:00:00Z")
    page.get_by_label("ClosureLens JSON").set_input_files("handoffs/LAB-001.json")
    page.get_by_role("button", name="Add review work").click()
    page.get_by_text("ClosureLens / CLAIMS", exact=True).first.wait_for()
    assert page.locator(".matrix tbody tr").count() == 3
