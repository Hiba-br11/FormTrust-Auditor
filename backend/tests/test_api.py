
import io
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Use isolated in-memory SQLite for tests
os.environ.setdefault('SECRET_KEY', 'test-secret')
os.environ.setdefault('PII_HASH_SALT', 'test-salt')
os.environ.setdefault('ADMIN_EMAIL', 'admin@example.com')
os.environ.setdefault('ADMIN_PASSWORD', 'admin123')
os.environ.setdefault('DATABASE_URL', 'sqlite+pysqlite:///:memory:')

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.main import app
from app.db.session import Base, get_db
from app.models.entities import User
from app.core.security import get_password_hash


@pytest.fixture()
def client():
    engine = create_engine(
        'sqlite+pysqlite:///:memory:',
        connect_args={'check_same_thread': False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # seed admin
    db = TestingSessionLocal()
    db.add(User(email='admin@example.com', hashed_password=get_password_hash('admin123'), role='Admin', is_active=True))
    db.commit()
    db.close()

    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def login(client, email='admin@example.com', password='admin123'):
    r = client.post('/auth/login', json={'email': email, 'mot_de_passe': password})
    assert r.status_code == 200, r.text
    return r.json()['access_token']


def auth(token):
    return {'Authorization': f'Bearer {token}'}


def test_health(client):
    r = client.get('/health')
    assert r.status_code == 200
    assert 'status' in r.json()


def test_login_and_roles(client):
    token = login(client)
    # create lecteur
    r = client.post('/auth/users', json={'email': 'lecteur@example.com', 'mot_de_passe': 'pass1234', 'role': 'Lecteur'}, headers=auth(token))
    assert r.status_code == 200
    # lecteur cannot import
    t2 = login(client, 'lecteur@example.com', 'pass1234')
    csv = 'id,nom,email,telephone,adresse,date,ip,user_agent,duree_saisie_s,message\n1,A,a@b.com,+21620123456,adr,2026-01-01 10:00:00,1.1.1.1,ua,10,msg\n'
    r = client.post('/import', files={'fichier': ('s.csv', csv, 'text/csv')}, headers=auth(t2))
    assert r.status_code == 403


def test_import_top20_stats_review_contract(client):
    token = login(client)
    csv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'sample_50.csv'))
    with open(csv_path, 'rb') as f:
        r = client.post('/import', files={'fichier': ('sample_50.csv', f, 'text/csv')}, headers=auth(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body['importees'] >= 1
    assert body['erreurs'] == 0
    assert 'batch_id' in body

    r = client.get('/top20', headers=auth(token))
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 20
    # contract fields
    for it in items:
        assert set(['id','score','raisons','nom','email','telephone','statut']).issuperset({'id','score','raisons'})
        assert isinstance(it['id'], int)
        assert isinstance(it['score'], int)
        assert 0 <= it['score'] <= 100
        assert isinstance(it['raisons'], list)
        assert len(it['raisons']) == 3
        assert all(isinstance(x, str) and x.strip() for x in it['raisons'])
    # sorted desc
    scores = [it['score'] for it in items]
    assert scores == sorted(scores, reverse=True)

    # review
    target = items[0]['id']
    r = client.post(f'/revue/{target}', json={'statut': 'doublon'}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()['statut'] == 'doublon'

    r = client.get('/stats', headers=auth(token))
    assert r.status_code == 200
    stats = r.json()
    for k in ['total','taux_doublons','taux_suspects','par_semaine']:
        assert k in stats
    assert stats['total'] == 50
    assert stats['taux_doublons'] >= 0


def test_rules_unit_cases(client):
    # use the rule engine directly
    from app.services.rules import score_submission
    from app.core.normalization import canonicalize_email, normalize_phone_e164

    # disposable + invalid phone + fast
    ctx = {'seen_emails': {}, 'ip_windows': {}, 'ip_counts': {}}
    row = {'email': 'x@yopmail.com', 'telephone': '000', 'duree_saisie_s': 1, 'ip': '1.1.1.1', 'date': None}
    score, reasons, norm = score_submission(row, ctx)
    assert score == 75  # 30 + 20 + 25
    assert 'Email jetable' in reasons
    assert 'Téléphone invalide' in reasons
    assert any('moins de 3 secondes' in r.lower() for r in reasons)
    assert len(reasons) == 3

    # same email seen
    ctx = {'seen_emails': {}, 'ip_windows': {}, 'ip_counts': {}}
    row1 = {'email': 's.benali+tag@gmail.com', 'telephone': '+21620123456', 'duree_saisie_s': 10, 'ip': '1.1.1.1', 'date': None}
    row2 = {'email': 's.benali@gmail.com', 'telephone': '+21620123456', 'duree_saisie_s': 10, 'ip': '1.1.1.2', 'date': None}
    s1, r1, n1 = score_submission(row1, ctx)
    s2, r2, n2 = score_submission(row2, ctx)
    assert s1 == 0
    assert s2 >= 40
    assert 'Même email déjà vu' in r2

    # ip > 5 in 10 min
    ctx = {'seen_emails': {}, 'ip_windows': {}, 'ip_counts': {}}
    base = datetime(2026,1,1,10,0,0,tzinfo=timezone.utc)
    scores = []
    for i in range(6):
        row = {'email': f'u{i}@example.com', 'telephone': '+21620123456', 'duree_saisie_s': 10, 'ip': '9.9.9.9', '_ts': base + timedelta(minutes=i)}
        # score_submission expects _ts in row
        s, rs, _ = score_submission(row, ctx)
        scores.append(s)
    assert scores[-1] >= 30
    assert any('IP' in r for r in rs)

    # clamp to 100
    ctx = {'seen_emails': {'dup@example.com': 1}, 'ip_windows': {'2.2.2.2': [base + timedelta(minutes=i) for i in range(6)]}, 'ip_counts': {}}
    row = {'email': 'dup@example.com', 'telephone': 'bad', 'duree_saisie_s': 1, 'ip': '2.2.2.2', '_ts': base + timedelta(minutes=6)}
    s, rs, _ = score_submission(row, ctx)
    assert s == 100
    assert len(rs) == 3
