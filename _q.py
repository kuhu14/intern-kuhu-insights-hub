import sys; sys.path.insert(0,"backend"); sys.path.insert(0,".")
from app.config import settings
from sqlalchemy import create_engine,text
e=create_engine(settings.database_url)
with e.connect() as c:
    q=lambda s:[tuple(r) for r in c.execute(text(s))]
    print(q("select version()"))
    for r in q("select table_schema,table_name,table_type from information_schema.tables where table_schema not in('pg_catalog','information_schema') order by 1,2"): print(r)
    for r in q("select table_name,ordinal_position,column_name,data_type,is_nullable,column_default from information_schema.columns where table_schema='public' order by 1,2"): print(r)
    for r in q("select conrelid::regclass::text,conname,pg_get_constraintdef(oid) from pg_constraint where connamespace='public'::regnamespace order by 1,2"): print(r)
    for r in q("select table_name from information_schema.views where table_schema='public'"): print("VIEW",r,q(f"select pg_get_viewdef('{r[0]}')"))
