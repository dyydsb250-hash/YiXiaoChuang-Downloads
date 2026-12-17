from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time, httpx, bs4
urls = {
'g-auth':'https://cloud.google.com/translate/docs/authentication',
'g-limit':'https://cloud.google.com/translate/quotas',
'g-lang':'https://cloud.google.com/translate/docs/languages',
'g-terms':'https://cloud.google.com/terms',
'g-web':'https://policies.google.com/terms?hl=en',
'm-auth':'https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/reference/authentication',
'm-lang':'https://learn.microsoft.com/en-us/azure/ai-services/translator/language-support',
'm-limit':'https://learn.microsoft.com/en-us/azure/ai-services/translator/service-limits',
'm-terms':'https://www.microsoft.com/en-us/servicesagreement',
'mm':'https://mymemory.translated.net/terms-and-conditions',
}
def get(k):
    t=time.perf_counter()
    try:
        r=httpx.get(urls[k],follow_redirects=True,timeout=20)
        print(k,r.status_code,round(time.perf_counter()-t,2),r.url,flush=True)
        soup=bs4.BeautifulSoup(r.text,'html.parser')
        Path('evidence',k+'.txt').write_text(soup.get_text('\n',strip=True),encoding='utf8')
    except Exception as e:print(k,e)
if __name__=='__main__':
    Path('evidence').mkdir(exist_ok=True)
    list(ThreadPoolExecutor(5).map(get,urls))
