import asyncio,json,threading,functools,os,time
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'docs/audits/v2'
class QuietHandler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
routes=json.loads((OUT/'route-inventory.json').read_text());todo=[r for r in routes if r['public_candidate']];results=[]
async def main():
 async with async_playwright() as p:
  browser=await p.chromium.launch(**({'executable_path':os.environ['TOOLNEST_CHROMIUM_PATH']} if os.environ.get('TOOLNEST_CHROMIUM_PATH') else {}),headless=True,args=['--disable-dev-shm-usage'])
  queue=asyncio.Queue()
  for r in todo:queue.put_nowait(r)
  async def worker():
   context=await browser.new_context();await context.route('**/*',lambda route:route.continue_() if route.request.method in ['GET','HEAD'] and route.request.url.startswith(base+'/') else route.abort())
   page=await context.new_page();errors=[]
   page.on('pageerror',lambda error:errors.append(str(error)[:300]))
   while not queue.empty():
    try:r=queue.get_nowait()
    except asyncio.QueueEmpty:break
    errors.clear();row={'path':r['repository_path'],'viewports':[],'audit_scope':'local Chromium render smoke; external requests and all writes blocked; no production or exhaustive interactions'}
    for width in [390,1440]:
     try:
      await page.set_viewport_size({'width':width,'height':900})
      response=await page.goto(base+'/'+r['repository_path'],wait_until='load',timeout=12000)
      await page.wait_for_timeout(60)
      metrics=await page.evaluate('''() => ({title:document.title,h1Count:document.querySelectorAll('h1').length,horizontalOverflow:document.documentElement.scrollWidth>innerWidth+1,scrollWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth,visibleBodyChars:document.body.innerText.length,brokenLoadedImages:[...document.images].filter(i=>i.complete&&i.currentSrc&&!i.naturalWidth).map(i=>i.getAttribute('src')),mainCount:document.querySelectorAll('main').length})''')
      row['viewports'].append({'width':width,'http_status':response.status if response else None,'metrics':metrics,'page_errors':list(errors)})
     except Exception as e:row['viewports'].append({'width':width,'audit_error':str(e)[:350]})
    results.append(row);r['testing_status']['browser']='local Chromium smoke at 390 and 1440px; see browser-route-coverage.json'
    queue.task_done()
    if len(results)%100==0:print('Completed',len(results),flush=True)
   await context.close()
  await asyncio.gather(*[worker() for _ in range(4)]);await browser.close()
asyncio.run(main());server.shutdown();server.server_close()
results.sort(key=lambda r:r['path']); (OUT/'browser-route-coverage.json').write_text(json.dumps({'routes_tested':len(results),'viewports':[390,1440],'results':results},indent=2)+'\n');(OUT/'route-inventory.json').write_text(json.dumps(routes,indent=2,ensure_ascii=False)+'\n')
print('Finished',len(results),'routes',flush=True)
