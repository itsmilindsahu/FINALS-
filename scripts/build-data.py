#!/usr/bin/env python3
"""Build CAT Daily's real video metadata with openpyxl and yt-dlp."""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'config/sources.json').read_text(encoding='utf-8'))
PREF = ['aditya tiwari', 'udit saini', 'raviprakash']
YOUTUBE_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
SKIPPED = []
FETCH_ERRORS = {}
QA_SOURCE_IDS = set()

def video_id(url):
    try:
        host = urlparse(url).netloc.lower()
        if host.endswith('youtu.be'):
            candidate = urlparse(url).path.strip('/').split('/')[0]
        else:
            q = parse_qs(urlparse(url).query)
            candidate = (q.get('v') or [''])[0]
            if not candidate and '/embed/' in url:
                candidate = url.split('/embed/',1)[1].split('?',1)[0]
            if not candidate:
                match=re.search(r'/(?:shorts|live)/([A-Za-z0-9_-]{11})(?:/|$)',urlparse(url).path)
                if match: candidate=match.group(1)
        return candidate if YOUTUBE_ID.fullmatch(candidate) else None
    except Exception: return None

def yt_meta(ids):
    if not ids: return {}
    cache_path=ROOT/'.cache/yt-dlp-metadata.json'
    legacy_cache=ROOT/'public/data/metadata-cache.json'
    try: found=json.loads(cache_path.read_text(encoding='utf-8'))
    except (OSError,ValueError):
        try: found=json.loads(legacy_cache.read_text(encoding='utf-8')); legacy_cache.unlink(missing_ok=True)
        except (OSError,ValueError): found={}
    def compact(obj):
        keys=('id','title','duration','availability','channel','uploader','_unavailable')
        return {k:obj.get(k) for k in keys if obj.get(k) is not None}
    found={vid:compact(obj) for vid,obj in found.items() if isinstance(obj,dict)}
    previous_skips=ROOT/'public/data/skipped.json'
    if previous_skips.exists():
        try:
            for item in json.loads(previous_skips.read_text(encoding='utf-8')):
                vid=item.get('id')
                reason=item.get('reason','Metadata unavailable')
                if vid and item.get('section')=='QA' and reason!='Private, deleted, unavailable, or metadata fetch failed' and not found.get(vid,{}).get('duration'):
                    found[vid]={'id':vid,'_unavailable':reason}
        except (OSError,ValueError): pass
    pending=[vid for vid in ids if not found.get(vid,{}).get('duration') and not found.get(vid,{}).get('_unavailable')]
    chunks=[pending[start:start+20] for start in range(0,len(pending),20)]
    if not chunks:
        cache_path.parent.mkdir(parents=True,exist_ok=True)
        cache_path.write_text(json.dumps(found,ensure_ascii=False),encoding='utf-8')
        return {vid:found[vid] for vid in ids if vid in found}
    def fetch(chunk):
        urls = [f'https://www.youtube.com/watch?v={v}' for v in chunk]
        result = subprocess.run(['yt-dlp','--no-warnings','--ignore-errors','--no-progress','--dump-json',*urls], cwd=ROOT, text=True, capture_output=True)
        rows=[]
        for line in result.stdout.splitlines():
            try: rows.append(json.loads(line))
            except ValueError: pass
        return rows,result.stderr
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs=[pool.submit(fetch,c) for c in chunks]
        completed=0
        for job in as_completed(jobs):
            rows,stderr=job.result()
            for obj in rows:
                if obj.get('id'): found[obj['id']]=compact(obj)
            cache_path.parent.mkdir(parents=True,exist_ok=True)
            cache_path.write_text(json.dumps(found,ensure_ascii=False),encoding='utf-8')
            completed+=1
            print(f'yt-dlp metadata batches: {completed}/{len(jobs)} ({len(found)} cached)',flush=True)
            for line in stderr.splitlines():
                match=re.search(r'\[youtube\]\s+([\w-]{11}):\s*(.*)',line)
                if match: FETCH_ERRORS[match.group(1)]=match.group(2).strip()
    return {vid:found[vid] for vid in ids if vid in found}

def playlist(url, section):
    cmd=['yt-dlp','--no-warnings','--ignore-errors','--no-progress','--flat-playlist','--dump-single-json',url]
    p=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True)
    try: data=json.loads(p.stdout)
    except ValueError:
        print(f'ERROR {section} playlist: yt-dlp did not return playlist metadata\n{p.stderr}',file=sys.stderr); return []
    out=[]
    for i,e in enumerate(data.get('entries') or []):
        vid=e.get('id')
        if not vid: continue
        if e.get('availability') not in (None,'public','unlisted'):
            SKIPPED.append({'section':section,'id':vid,'reason':f"Playlist entry availability: {e.get('availability')}"}); continue
        title=e.get('title') or ''
        parts=[x.strip() for x in title.split('|') if x.strip()]
        topic=parts[-1] if section=='DILR' and len(parts)>1 else (e.get('playlist_title') or data.get('title') or section)
        subtopic=' · '.join(parts[1:-1]) if section=='DILR' and len(parts)>2 else ''
        out.append({'id':vid,'section':section,'topic':topic,'subtopic':subtopic,'teacher':e.get('channel') or e.get('uploader') or data.get('channel') or data.get('uploader') or '', 'title':title, 'duration':e.get('duration') or 0,'order':i+1})
    for line in p.stderr.splitlines():
        if any(k in line.lower() for k in ('private video','video unavailable','has been removed','deleted')):
            SKIPPED.append({'section':section,'reason':line.strip()})
    return out

def qa_rows(path):
    sheet=openpyxl.load_workbook(path,data_only=True).active
    area=topic=''; candidates=[]; seen=set()
    for row in sheet.iter_rows(min_row=1):
        vals=[c.value for c in row]
        if vals[0] is not None: area=str(vals[0]).strip()
        if vals[1] is not None: topic=str(vals[1]).strip()
        teacher=str(vals[3] or '').strip()
        if not area or not topic: continue
        label=' '.join([area,topic,str(vals[2] or ''),teacher]).lower()
        is_revision=any(w in label for w in ('revision','solved question','marathon','ultimatum','pyq revision'))
        for c in row[4:]:
            url=c.hyperlink.target if c.hyperlink else ''
            if not url or ('youtube.com' not in url and 'youtu.be' not in url): continue
            vid=video_id(url)
            if not vid: SKIPPED.append({'section':'QA','url':url,'reason':'Could not parse YouTube video ID'}); continue
            QA_SOURCE_IDS.add(vid)
            key=(vid,area,topic,teacher,is_revision)
            if key in seen: continue
            seen.add(key)
            candidates.append({'id':vid,'section':'QA','topic':topic,'subtopic':area,'teacher':teacher,'title':'','duration':0,'order':len(candidates)+1,'revision':is_revision})
    # Per topic choose the highest-priority available teacher. Keep other eligible teacher rows as alternates.
    groups={}
    for v in candidates: groups.setdefault((v['subtopic'],v['topic'],v['revision']),[]).append(v)
    main=[]; alternates=[]; revision=[]
    for group in groups.values():
        rank=lambda v: next((i for i,n in enumerate(PREF) if n in v['teacher'].lower()),len(PREF))
        eligible=[v for v in group if rank(v)<len(PREF)]
        if group[0]['revision']:
            revision.extend(group)
            continue
        if not eligible:
            for v in group: SKIPPED.append({'section':'QA','id':v['id'],'reason':f"Teacher not in priority list: {v['teacher']}"})
            continue
        selected_rank=min(rank(v) for v in eligible)
        chosen=[v for v in eligible if rank(v)==selected_rank]
        rest=[v for v in group if v not in chosen]
        main.extend(chosen); alternates.extend(rest)
    return main,alternates,revision

def main():
    workbook=ROOT/CONFIG['qaWorkbook']
    if not workbook.exists():
        raise SystemExit(f'Missing workbook: {workbook}')
    qa,alt,rev=qa_rows(workbook)
    dilr=playlist(CONFIG['playlists']['DILR'],'DILR')
    varc=playlist(CONFIG['playlists']['VARC'],'VARC')
    # Obtain authoritative title/duration and test availability for all unique IDs.
    all_videos=qa+alt+rev
    ids=list(dict.fromkeys(v['id'] for v in all_videos))
    meta=yt_meta(ids)
    for v in all_videos:
        m=meta.get(v['id'])
        if not m or not m.get('duration'):
            reason=(m or {}).get('_unavailable') or FETCH_ERRORS.get(v['id'],'Private, deleted, unavailable, or metadata fetch failed')
            SKIPPED.append({'section':v['section'],'id':v['id'],'reason':reason})
            continue
        v['title']=m.get('title') or ''
        v['duration']=int(m.get('duration') or 0)
        v['teacher']=v['teacher'] or m.get('channel') or m.get('uploader') or ''
        v.pop('revision',None)
    # Include only records with authoritative metadata.
    available={v['id'] for v in all_videos if v['id'] in meta and meta[v['id']].get('duration') is not None}
    outputs=[]
    def add(videos,tag=''):
        for i,v in enumerate(videos):
            if v['section']=='QA' and v['id'] not in available: continue
            item=dict(v); item['order']=i+1
            if tag: item['group']=tag
            outputs.append(item)
    add(qa); add(alt,'Alternate explanations'); add(rev,'Revision pool')
    add([v for v in dilr if v['duration']>0]); add([v for v in varc if v['duration']>0])
    # Ensure globally unique per section, including QA overlap.
    unique=[]; seen=set()
    for v in outputs:
        k=(v['section'],v['id'])
        if k not in seen: seen.add(k); unique.append(v)
    (ROOT/'public/data').mkdir(parents=True,exist_ok=True)
    (ROOT/'public/data/videos.json').write_text(json.dumps(unique,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'public/data/skipped.json').write_text(json.dumps(SKIPPED,ensure_ascii=False,indent=2),encoding='utf-8')
    counts={s:sum(1 for x in unique if x['section']==s) for s in ('QA','DILR','VARC')}
    print('Built',len(unique),'videos; counts:',counts)
    print(f"QA unique source IDs: {len(QA_SOURCE_IDS)}; included: {counts['QA']}; skipped/unavailable: {sum(1 for x in SKIPPED if x.get('section')=='QA' and x.get('id'))}")
    print('Alternate explanations:',sum(1 for x in unique if x.get('group')=='Alternate explanations'))
    print('Revision pool:',sum(1 for x in unique if x.get('group')=='Revision pool'))
    print('Skipped:',len(SKIPPED))
    for x in SKIPPED: print('SKIPPED',x)
    for s in ('DILR','VARC'):
        n=sum(1 for x in unique if x['section']==s)
        print(f'{s}: playlist entries built = {n}')

if __name__=='__main__': main()
