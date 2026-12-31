#!/usr/bin/env python3
"""Fetch only configured JAM MA playlists; never edits CAT data."""
import json, re, subprocess, sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = json.loads((ROOT / 'config/sources.json').read_text(encoding='utf-8'))
JAM = SETTINGS['jamTrack']
OUT = ROOT / 'public/data'

def run_ytdlp(url, flat=True):
    args=['yt-dlp','--no-warnings','--ignore-errors','--no-progress']
    if flat: args += ['--flat-playlist','--dump-single-json',url]
    else: args += ['--dump-json',url]
    p=subprocess.run(args,cwd=ROOT,text=True,capture_output=True)
    if p.returncode and not p.stdout.strip():
        raise RuntimeError(p.stderr.strip() or f'yt-dlp failed for {url}')
    return json.loads(p.stdout) if flat else [json.loads(x) for x in p.stdout.splitlines() if x.strip()]

def main():
    records=[]; skipped=[]
    for playlist_order, source in enumerate(JAM['playlists'],1):
        url=source['url']; topic=source['topic']; pid=(parse_qs(urlparse(url).query).get('list') or [''])[0]
        try: data=run_ytdlp(url)
        except Exception as exc:
            skipped.append({'topic':topic,'playlistId':pid,'reason':str(exc)})
            print(f'SKIPPED playlist {topic}: {exc}',file=sys.stderr); continue
        entries=data.get('entries') or []
        ids=[e.get('id') for e in entries if e.get('id')]
        need_meta=[e for e in entries if e.get('id') and (not e.get('title') or not e.get('duration'))]
        metadata={}
        for start in range(0,len(need_meta),15):
            urls=[f"https://www.youtube.com/watch?v={e['id']}" for e in need_meta[start:start+15]]
            for item in urls:
                try:
                    for m in run_ytdlp(item,flat=False): metadata[m.get('id')]=m
                except Exception as exc:
                    skipped.append({'topic':topic,'id':item.rsplit('=',1)[-1],'reason':str(exc)})
        for order,e in enumerate(entries,1):
            vid=e.get('id')
            if not vid: skipped.append({'topic':topic,'playlistId':pid,'order':order,'reason':'Playlist entry has no video ID'}); continue
            m=metadata.get(vid,{})
            title=e.get('title') or m.get('title')
            duration=e.get('duration') or m.get('duration')
            if not title or not duration:
                skipped.append({'topic':topic,'id':vid,'title':title,'reason':'Real title or duration unavailable from yt-dlp'}); continue
            records.append({'id':vid,'track':'jam','topic':topic,'subtopic':'','teacher':e.get('channel') or m.get('channel') or m.get('uploader') or '', 'title':title,'duration':int(duration),'order':order,'playlistOrder':playlist_order,'playlistId':pid})
    dedup=[]; seen=set()
    for v in records:
        if v['id'] in seen:
            skipped.append({'topic':v['topic'],'id':v['id'],'reason':'Duplicate video ID across configured playlists'})
        else: seen.add(v['id']); dedup.append(v)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'jam.json').write_text(json.dumps(dedup,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'jam-skipped.json').write_text(json.dumps(skipped,ensure_ascii=False,indent=2),encoding='utf-8')
    print('JAM counts by playlist:')
    for p in JAM['playlists']:
        rows=[v for v in dedup if v['topic']==p['topic']]
        print(f"  {p['topic']}: {len(rows)} videos, {sum(v['duration'] for v in rows)//60} minutes")
    print(f'Total included: {len(dedup)}; skipped: {len(skipped)}')

if __name__=='__main__': main()
