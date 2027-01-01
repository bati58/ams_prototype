"""Phase 8A. Exercise competing forms in separate server sessions and offline tabs."""
import argparse
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright
from qa import TEST_PASSWORD
from verify import running


def exercise(browser, url, offline):
    errors = []
    with ExitStack() as stack:
        def context():
            ctx = browser.new_context(offline=offline, reduced_motion='reduce')
            stack.callback(ctx.close)
            return ctx

        shared = context() if offline else None

        def sign_in(actor, width=1440):
            page = (shared or context()).new_page()
            page.set_default_timeout(12000)
            page.set_viewport_size(dict(width=width, height=900))
            page.on('pageerror', lambda err: errors.append(str(err)[:200]))
            page.goto(url)
            page.fill('#user-id', actor)
            page.fill('#entry-key', 'AMSdemo7' if offline else TEST_PASSWORD)
            page.click('#submit-login')
            frame = page.frame_locator('#portal')
            frame.locator('.hero').wait_for()
            return page, frame

        def act(frame, command):
            frame.locator('[data-act="' + command + '"]:visible').first.click()

        def save(frame):
            act(frame, 'commit')
            frame.locator('.saved-notice').wait_for()

        def mark(frame, value):
            act(frame, 'mark:S01-CSE210')
            frame.locator('#mark').fill(value)
            frame.locator('[form=mark-form]').click()

        def feedback(frame, reason):
            act(frame, 'review:S01-CSE210')
            act(frame, 'return')
            frame.locator('#reason').fill(reason)
            frame.locator('[form=return-form]').click()

        student, f = sign_in('S01')
        act(f, 'course:CSE210')
        save(f)
        student.close()

        first, one = sign_in('I01')
        second, two = sign_in('I01', 360)
        mark(one, '78')
        mark(two, '0')
        reporter, desk = sign_in('S02')
        act(desk, 'go:support')
        desk.locator('[data-support=create]').click()
        for key in ('title','message'):
            desk.locator('[name='+key+']').fill('Example '+key)
        desk.locator('[form=support-form]').click()
        expect(desk.locator('#support-page .report-status')).to_contain_text('sent.')
        reporter.close()
        save(one)
        first.close()
        print('PASS Unrelated report did not interrupt the open mark form')

        if not offline:
            # A conflict followed by an interrupted refresh must keep the input.
            def interrupt_refresh(route):
                if route.request.post_data_json['action'] == 'view':
                    route.abort()
                else:
                    route.continue_()
            second.route('**/api', interrupt_refresh)
        act(two, 'commit')
        if not offline:
            expect(two.locator('#pop-title')).to_have_text('Latest record unavailable')
            expect(two.locator('.conflict-draft p')).to_have_text('0 / 100')
            second.unroute('**/api', interrupt_refresh)
            act(two, 'check-draft')
        expect(two.locator('.conflict-draft p')).to_have_text('0 / 100')
        expect(two.locator('#pop')).to_contain_text('78 / 100')
        assert not two.locator('[data-act="commit"]').count()
        second.keyboard.press('Escape')
        act(two, 'keep-editing')
        expect(two.locator('.conflict-draft p')).to_have_text('0 / 100')
        print('PASS Competing mark refused, saved mark and unsent zero visible separately')

        old_page, old = sign_in('R01')
        reason = 'Review the original <total> & confirm.'
        feedback(old, reason)
        latest_page, latest = sign_in('R01')
        feedback(latest, 'Please check the mark.')
        save(latest)
        latest_page.close()

        act(two, 'check-draft')
        act(two, 'review-draft')
        expect(two.locator('#mark')).to_have_value('0')
        expect(two.locator('#pop')).to_contain_text('Please check the mark.')
        two.locator('#mark').fill('82')
        two.locator('[form=mark-form]').click()
        save(two)
        second.close()

        act(old, 'commit')
        expect(old.locator('.conflict-draft p')).to_have_text(reason)
        expect(old.locator('#pop')).to_contain_text('82 / 100')
        assert not old.locator('[data-act="commit"]').count()
        act(old, 'review-draft')
        expect(old.locator('#reason')).to_have_value(reason)
        expect(old.locator('#pop')).to_contain_text('v4')
        old.locator('[form=return-form]').click()
        print('PASS Returned work needs a fresh review, and a stale return retains the original reason')

        reset_page, reset = sign_in('R01')
        act(reset, 'go:events')
        expect(reset.locator('#main .events li')).to_have_count(4)
        act(reset, 'dataset')
        act(reset, 'reset')
        act(reset, 'reset-confirm')
        reset.locator('.hero').wait_for()
        if offline:
            expect(old.locator('#pop')).not_to_be_visible()
        else:
            act(old, 'commit')
            expect(old.locator('#pop-title')).to_have_text('Sample reset')
        expect(old.locator('body')).not_to_contain_text(reason)
        assert not old.locator('.conflict-draft, #reason').count()
        print('PASS Reset clears the old form and never applies its draft')
        assert not errors, errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--html', type=Path, default=Path(__file__).with_name('AMS-Standalone.html'))
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or shutil.which('chromium'))
        try:
            print('Server sessions')
            with TemporaryDirectory() as folder, running(Path(folder)) as url:
                exercise(browser, url, False)
            print('Standalone tabs')
            exercise(browser, args.html.resolve().as_uri(), True)
        finally:
            browser.close()
