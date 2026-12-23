import os, shutil
from playwright.sync_api import sync_playwright
from engine import sample
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1360,'height':920})
    p.set_default_timeout(15000)
    p.on('pageerror',lambda e:print('ERROR',e))
    p.goto(os.getenv('URL','http://localhost:8112'))
    p.wait_for_load_state('networkidle')
    p.locator('[name=password]').fill(os.getenv('PRAI_PASSWORD','demo7'))
    def click(t):p.get_by_text(t,exact=True).first.click()
    click('Open workspace')
    p.get_by_text('Open example').wait_for()
    p.screenshot(path='dashboard.png')
    click('Explore checklists')
    click('Kerala')
    p.get_by_text('Start SE020A rehearsal').wait_for()
    p.screenshot(path='PRAI-rules.png',full_page=True)
    click('Start SE020A rehearsal')
    p.get_by_text('Unmatched',exact=True).wait_for()
    import io,zipfile
    packet=zipfile.ZipFile(io.BytesIO(p.request.get(os.getenv('URL','http://localhost:8112')+p.get_by_text('Download practice packet').get_attribute('href')).body()))
    p.locator('input[type=file]').set_input_files(dict(name='lens.pdf',mimeType='application/pdf',buffer=packet.read('Lens barcode.pdf')))
    p.get_by_text('Documents processed').wait_for()
    for k in ['Procedure note','Discharge summary','Lens barcode']:
        btn=p.get_by_text('Confirm '+k,exact=True)
        btn.locator('..').locator('input').fill('Reviewed mock document')
        btn.click()
        btn.wait_for(state='detached')
    click('Sign off readiness')
    p.get_by_text('Ready',exact=True).first.wait_for()
    browser.close()
    print('Browser policy check passed')
