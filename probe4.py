import os, sys, json, time, urllib.request, urllib.error, urllib.parse

def http(url, method='GET', headers=None, body=None, timeout=20):
    h={'User-Agent':'probe4/1.0'}
    if headers: h.update(headers)
    data=None
    if body is not None:
        data=json.dumps(body).encode(); h['Content-Type']='application/json'
    req=urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e:
        try: return e.code, e.read().decode('utf-8','replace')
        except Exception: return e.code, ''
    except Exception as e:
        return -1, repr(e)[:200]

def mint(aud):
    u=os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']; t=os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']
    sep='&' if '?' in u else '?'
    st,b=http(u+sep+'audience='+urllib.parse.quote(aud), headers={'Authorization':'Bearer '+t,'Accept':'application/json'})
    if st==200:
        try: return json.loads(b).get('value')
        except Exception: return None
    print('P4|MINT_FAIL st=%s %s'%(st,b[:160].replace('\n',' '))); return None

def sts(proj,pool,prov,idt):
    aud='//iam.googleapis.com/projects/%s/locations/global/workloadIdentityPools/%s/providers/%s'%(proj,pool,prov)
    form=urllib.parse.urlencode({
        'grant_type':'urn:ietf:params:oauth:grant-type:token-exchange','audience':aud,
        'scope':'https://www.googleapis.com/auth/cloud-platform',
        'requested_token_type':'urn:ietf:params:oauth:token-type:access_token',
        'subject_token_type':'urn:ietf:params:oauth:token-type:jwt','subject_token':idt}).encode()
    req=urllib.request.Request('https://sts.googleapis.com/v1/token', data=form, method='POST',
        headers={'Content-Type':'application/x-www-form-urlencoded','User-Agent':'probe4/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read()).get('access_token'), ''
    except urllib.error.HTTPError as e:
        try: b=e.read().decode('utf-8','replace')
        except Exception: b=''
        return e.code, None, b[:240]
    except Exception as e:
        return -1, None, repr(e)[:160]

proj=sys.argv[1]; pool=sys.argv[2]; prov=sys.argv[3]
aud='//iam.googleapis.com/projects/%s/locations/global/workloadIdentityPools/%s/providers/%s'%(proj,pool,prov)
idt=mint(aud)
if not idt: sys.exit(0)
st,ft,err=sts(proj,pool,prov,idt)
print('P4|FED STS=%s toklen=%s err=%s'%(st,len(ft) if ft else 0,err.replace('\n',' ')))
if not ft: sys.exit(0)
H={'Authorization':'Bearer '+ft}
checks=[
 ('AR_ID_oss-exit-gate-prod','https://artifactregistry.googleapis.com/v1/projects/oss-exit-gate-prod/locations/us/repositories'),
 ('AR_ID_305452601764_global','https://artifactregistry.googleapis.com/v1/projects/305452601764/locations/global/repositories'),
 ('RMGET_oss-exit-gate-prod','https://cloudresourcemanager.googleapis.com/v1/projects/oss-exit-gate-prod'),
 ('RMGET_305452601764','https://cloudresourcemanager.googleapis.com/v1/projects/305452601764'),
 ('VTXMODELS_oss-exit-gate-prod','https://aiplatform.googleapis.com/v1/projects/oss-exit-gate-prod/locations/global/models'),
 ('GCSLIST_oss-exit-gate-prod','https://storage.googleapis.com/storage/v1/b?project=oss-exit-gate-prod&maxResults=5'),
]
for name,u in checks:
    st,b=http(u,headers=H); print('P4|%s => %s %s'%(name,st,b[:260].replace('\n',' ')))
    time.sleep(0.6)
print('P4|DONE')
