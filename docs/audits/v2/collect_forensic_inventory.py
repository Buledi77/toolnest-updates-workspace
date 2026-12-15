import json,re,hashlib,csv,collections,sys
from pathlib import Path
from urllib.parse import urlsplit,urljoin,unquote
from lxml import html
ROOT=Path(__file__).resolve().parents[3]; OUT=ROOT/'docs/audits/v2'; BASE='https://www.toolnestai.tech'
sys.path.insert(0,str(ROOT/'scripts')); import site_audit
load=lambda p:json.loads((ROOT/p).read_text())
v1=load('data/tools-v1.json'); structured={}; all_struct=[]
for p in sorted((ROOT/'data/tools').glob('*.json'))+sorted((ROOT/'data/tools-v2').rglob('*.json')):
 d=json.loads(p.read_text()); key=d.get('identity',{}).get('id');all_struct.append((str(p.relative_to(ROOT)),d)); structured.setdefault(key,[]).append((str(p.relative_to(ROOT)),d))
ledger=load('data/evidence/evidence-ledger.json'); claims=collections.defaultdict(list)
for c in ledger.get('claims',[]):claims[c.get('tool_id')].append(c)
sitemap=set(re.findall(r'<loc>\s*(.*?)\s*</loc>',(ROOT/'sitemap.xml').read_text()))
audit=site_audit.audit(); findings=collections.defaultdict(list)
for i in audit['issues']: findings[i['page']].append(i)
files=sorted(p for p in ROOT.rglob('*.html') if not any(x in {'.git','node_modules','.venv','.cache','dist','build','.vercel'} for x in p.relative_to(ROOT).parts))
route_rows=[]; inbound=collections.Counter(); canonical_groups=collections.defaultdict(list); title_groups=collections.defaultdict(list)
for p in files:
 rel=p.relative_to(ROOT).as_posix(); text=p.read_text(errors='replace'); tree=html.fromstring(text); url=BASE+('/' if rel=='index.html' else '/'+rel)
 fixture=rel.startswith('data/'); utility=bool(re.fullmatch(r'google[0-9a-f]+\.html',p.name)) or '/embed/' in rel
 if fixture: kind='test-fixture'
 elif utility: kind='verification-document' if re.fullmatch(r'google[0-9a-f]+\.html',p.name) else 'embed'
 elif rel=='index.html':kind='homepage'
 elif p.name=='index.html':kind=rel.split('/')[0]+'-hub'
 elif rel in ['404.html']:kind='error-page'
 elif rel.startswith('tools/') and any(x in p.stem for x in ['decision-engine','stack-analyzer','overlap-checker','workflow-explorer','seo-cost-calculator']):kind='interactive-decision-tool'
 elif rel.startswith('tools/') and p.stem in ['price-and-limit-changes','state-of-seo-pricing-2026']:kind='research-report'
 elif rel.startswith('tools/'):kind='product-profile'
 elif rel.startswith(('category/','alternatives/','compare/','best/','goals/','authors/')):kind={'category':'category','alternatives':'alternatives','compare':'comparison','best':'buying-guide','goals':'goal-guide','authors':'author'}[rel.split('/')[0]]
 else:kind='legal' if p.stem in ['privacy','terms','affiliate-disclosure'] else 'editorial-policy-or-company'
 metas=lambda key:tree.xpath('//meta[translate(@name,"ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz")=$k]/@content',k=key)
 title=' '.join(tree.xpath('//title/text()')); canonical=tree.xpath('//link[contains(concat(" ",normalize-space(@rel)," ")," canonical ")]/@href'); robots=metas('robots')
 deps=sorted(set(tree.xpath('//script[@src]/@src|//link[contains(concat(" ",normalize-space(@rel)," ")," stylesheet ")]/@href|//img/@src')))
 fetches=sorted(set(re.findall(r'''["'](/data/[^"'\s<>]+)["']''',text)))
 local_broken=[]; broken_fragments=[]
 for href in tree.xpath('//a/@href'):
  dest=urlsplit(urljoin(url,href))
  if dest.netloc not in ['www.toolnestai.tech','toolnestai.tech'] or dest.scheme not in ['http','https']: continue
  target=unquote(dest.path).lstrip('/') or 'index.html';target+='index.html' if target.endswith('/') else ''
  if not (ROOT/target).exists() and not Path(target).suffix and (ROOT/(target+'.html')).exists():target+='.html'
  if (ROOT/target).is_file():
   inbound[target]+=1
   if dest.fragment and href.startswith('#') and not tree.xpath('//*[@id=$id or @name=$id]',id=unquote(dest.fragment)):broken_fragments.append(href)
  else:local_broken.append(href)
 forms=[{'action':f.get('action','same-page-or-JavaScript'),'method':f.get('method','get'),'id':f.get('id')} for f in tree.xpath('//form')]
 interactive=[{'tag':e.tag,'id':e.get('id'),'type':e.get('type'),'name':e.get('name')} for e in tree.xpath('//input|//select|//textarea|//button')]
 sources=['checked-in HTML']; slug=p.stem
 matches=[i for i,t in enumerate(v1) if (t.get('slug') or t.get('id'))==slug]
 sources += [f'data/tools-v1.json#/{i}' for i in matches]
 sources += [r[0] for r in structured.get(slug,[])]
 if fetches:sources+=fetches
 template='directory-custom' if rel=='tools/index.html' else 'profile-layout' if '/assets/profile-layout.css' in text else 'decision-app-inline' if kind=='interactive-decision-tool' else kind
 condition=[i['kind'] for i in findings[rel]]
 if local_broken:condition.append('unresolved-static-href')
 if broken_fragments:condition.append('missing-same-page-fragment')
 row={'url':url,'repository_path':rel,'public_candidate':not fixture,'page_type':kind,'template_observed':template,'main_purpose':(tree.xpath('string(//h1)') or title or kind).strip(),'content_sources':sources,'dependencies':deps,'data_dependencies_observed':fetches,'functional_elements':interactive,'forms':forms,'seo':{'title':title,'descriptions':metas('description'),'canonicals':canonical,'robots':robots,'h1_count':len(tree.xpath('//h1')),'jsonld_blocks':len(tree.xpath('//script[@type="application/ld+json"]'))},'indexability':{'html_noindex':any('noindex' in x.lower() for x in robots),'sitemap_member':url in sitemap,'production_headers_verified':False},'condition':sorted(set(condition)) or ['no-finding-in-static-checks'],'broken_links_unresolved':sorted(set(local_broken)),'missing_local_fragments':sorted(set(broken_fragments)),'recommended_improvements':(['Perform route-specific editorial and functional review; static result is not sign-off'] if not condition else ['Triage '+c+'; preserve intentional exclusions' for c in sorted(set(condition))]),'testing_status':{'static':'inspected','browser':'pending-this-audit','production':'not-verified','interaction':'not-exhaustively-tested'}}
 route_rows.append(row)
 for c in canonical:canonical_groups[c].append(rel)
 if title:title_groups[title].append(rel)
for row in route_rows:row['inbound_static_links']=inbound[row['repository_path']]
listing_rows=[]
for i,t in enumerate(v1):
 slug=t.get('slug') or t.get('id'); recs=structured.get(t.get('id') or slug,[]); primary=next((d for p,d in recs if p.startswith('data/tools/')),recs[0][1] if recs else {})
 identity=primary.get('identity',{}); discovery=primary.get('discovery',{}); evidence=primary.get('evidence',{}); ed=primary.get('editorial',{}); freshness=primary.get('freshness',{}); trust=t.get('toolnestTrust',{})
 cs=claims.get(t.get('id') or slug,[]); stale=[c['claim_id'] for c in cs if c.get('stale_after') and c['stale_after'][:10] <= '2026-12-14']; conflicted=[c['claim_id'] for c in cs if c.get('status') in ['disputed','official_source_conflict','needs_review']]
 missing=[]
 for k,val in [('stable_catalogue_id',t.get('id')),('official_url',identity.get('official_url') or t.get('site') or trust.get('officialSiteUrl')),('source_evidence',evidence.get('sources')),('last_verification',freshness.get('last_verified_at') or t.get('lastVerified')),('use_cases',discovery.get('use_cases')),('audiences',discovery.get('audiences'))]:
  if not val:missing.append(k)
 score=50*bool(conflicted)+30*bool(stale)+20*('source_evidence' in missing)+10*('stable_catalogue_id' in missing)+5*('official_url' in missing)
 route='/tools/'+str(slug)+'.html'; record={'audit_key':f'v1-row-{i}:{slug}','record_index':i,'tool_id_recorded':t.get('id'),'slug_recorded':slug,'name_recorded':t.get('name'),'official_name_independently_verified_this_audit':False,'official_website_recorded':identity.get('official_url') or t.get('site') or trust.get('officialSiteUrl') or None,'product_status_recorded':identity.get('status'),'primary_category_recorded':(discovery.get('categories') or [t.get('cat') or t.get('category')])[0],'secondary_categories_recorded':discovery.get('categories',[])[1:],'use_cases_recorded':discovery.get('use_cases',[]),'target_audience_recorded':discovery.get('audiences',[]),'verification_status_recorded':trust.get('verificationStatus'),'pricing_status_raw':t.get('pricing_status'),'pricing_status_display':trust.get('pricingStatus'),'sources_recorded':evidence.get('sources',[]),'evidence_collection_date_this_audit':None,'last_verification_recorded':freshness.get('last_verified_at') or t.get('lastVerified'),'researcher_recorded':ed.get('review_owner'),'audit_process_id':'stage1-repository-reconciliation-2026-12-14','missing_information':missing,'conflicting_claim_ids_recorded':conflicted,'evidence_conflicts_recorded':evidence.get('conflicts',[]),'review_status_recorded':ed.get('review_status'),'editorial_approval_status_independently_verified':False,'hands_on_claim_recorded':evidence.get('handsOn') is True,'structured_record_paths':[p for p,d in recs],'claim_count':len(cs),'claim_status_counts':dict(collections.Counter(c.get('status','missing') for c in cs)),'claims_due_or_overdue':stale,'profile_path_expected':route,'profile_file_exists':(ROOT/route.lstrip('/')).is_file(),'profile_in_sitemap':BASE+route in sitemap,'traffic_rank':None,'popularity_rank':None,'priority_score_proposed':score,'priority_reason':['conflicting_or_review_claims']*bool(conflicted)+['due_or_overdue_claims']*bool(stale)+missing,'new_verification_awarded':False}
 record['structured_evidence_join_scope']='explicit-ID candidate' if t.get('id') else 'slug-based candidate only; identity reconciliation required before inheriting evidence'
 record['evidence_reverified_this_audit']=False
 listing_rows.append(record)
queue=sorted(listing_rows,key=lambda r:(-r['priority_score_proposed'],r['slug_recorded']))
for rank,r in enumerate(queue,1):r['proposed_queue_rank']=rank
catalogue_ids=[t.get('id') for t in v1 if t.get('id')];slugs=[t.get('slug') or t.get('id') for t in v1]
summary={'audit_date':'2026-12-14','catalogue_rows':len(v1),'explicit_id_rows':len(catalogue_ids),'without_id_rows':sum(not t.get('id') for t in v1),'unique_route_slugs':len(set(slugs)),'duplicate_explicit_ids':{k:v for k,v in collections.Counter(catalogue_ids).items() if v>1},'duplicate_route_slugs':{k:v for k,v in collections.Counter(slugs).items() if v>1},'structured_tools_files':sum(p.startswith('data/tools/') for p,d in all_struct),'structured_v2_files':sum(p.startswith('data/tools-v2/') for p,d in all_struct),'structured_v2_extra_ids':sorted({d.get('identity',{}).get('id') for p,d in all_struct if p.startswith('data/tools-v2/')} - set(catalogue_ids)),'catalogue_profile_files_existing':sum(r['profile_file_exists'] for r in listing_rows),'catalogue_profiles_in_sitemap':sum(r['profile_in_sitemap'] for r in listing_rows),'unique_catalogue_profiles_in_sitemap':len({r['profile_path_expected'] for r in listing_rows if r['profile_in_sitemap']}),'unique_catalogue_profile_paths':len({r['profile_path_expected'] for r in listing_rows}),'catalogue_display_verification':dict(collections.Counter(str(r['verification_status_recorded']) for r in listing_rows)),'raw_pricing_status':dict(collections.Counter(str(r['pricing_status_raw']) for r in listing_rows)),'display_pricing_status':dict(collections.Counter(str(r['pricing_status_display']) for r in listing_rows)),'catalogue_recorded_hands_on_true':sum(r['hands_on_claim_recorded'] for r in listing_rows),'recorded_evidence_sources_present':sum(bool(r['sources_recorded']) for r in listing_rows),'catalogue_records_with_claims':sum(bool(r['claim_count']) for r in listing_rows),'claim_ledger_counts':{k:len(v) for k,v in ledger.items() if isinstance(v,list)},'ledger_claim_statuses':dict(collections.Counter(c.get('status') for c in ledger['claims'])),'html_files':len(files),'public_html_candidates':sum(r['public_candidate'] for r in route_rows),'sitemap_entries':len(sitemap),'route_types':dict(collections.Counter(r['page_type'] for r in route_rows)),'duplicate_canonicals':{k:v for k,v in canonical_groups.items() if len(v)>1},'duplicate_titles':{k:v for k,v in title_groups.items() if len(v)>1},'unlinked_public_candidates':[r['repository_path'] for r in route_rows if not r['inbound_static_links'] and r['public_candidate'] and r['repository_path']!='index.html'],'routes_with_unresolved_links':sum(bool(r['broken_links_unresolved']) for r in route_rows),'routes_with_missing_fragments':sum(bool(r['missing_local_fragments']) for r in route_rows),'live_database_verified':False,'new_tool_verifications_performed':0}
if (OUT/'browser-route-coverage.json').exists():
 covered={r['path'] for r in json.loads((OUT/'browser-route-coverage.json').read_text()).get('results',[])}
 for row in route_rows:
  if row['repository_path'] in covered: row['testing_status']['browser']='previous local Chromium smoke available; rerun if HTML changed; see browser-route-coverage.json'
for name,obj in [('route-inventory.json',route_rows),('catalogue-audit-records.json',listing_rows),('reconciliation-summary.json',summary)]: (OUT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
with (OUT/'verification-queue-proposal.csv').open('w') as f:
 keys=['proposed_queue_rank','audit_key','tool_id_recorded','slug_recorded','name_recorded','priority_score_proposed','priority_reason','traffic_rank','popularity_rank','new_verification_awarded'];w=csv.DictWriter(f,keys,extrasaction='ignore');w.writeheader();w.writerows(queue)
# Inventory all source/data/config files, without recording contents or secret values.
tracked=__import__('subprocess').check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0'); inv=[]
for rel in tracked:
 if not rel or not (ROOT/rel).is_file():continue
 p=ROOT/rel; bucket=rel.split('/')[0] if '/' in rel else 'root';inv.append({'path':rel,'directory':bucket,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'inspection':'HTML parsed' if p.suffix=='.html' else 'JSON parsed' if p.suffix=='.json' else 'file inventory; selected critical files manually reviewed'})
(OUT/'repository-file-inventory.json').write_text(json.dumps(inv,indent=2)+'\n')
print(json.dumps(summary,indent=2))
