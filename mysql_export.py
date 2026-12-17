"""Optional: copy local SQLite tables into a dedicated MySQL 8 database."""
import argparse, os, sqlite3, getpass
from pathlib import Path
from src.ingest import ROOT


def main():
    import mysql.connector
    p=argparse.ArgumentParser(); p.add_argument('--host',default='localhost'); p.add_argument('--user',default='root'); p.add_argument('--database',default='ipl_recruitment'); p.add_argument('--sqlite',type=Path,default=ROOT/'outputs/ipl.sqlite'); p.add_argument('--replace',action='store_true',help='Confirm rebuild of the four cricket tables in the dedicated database'); a=p.parse_args()
    if not a.replace: p.error('Use --replace to confirm the cricket tables will be rebuilt.')
    if not a.sqlite.is_file(): p.error('Run the pipeline first.')
    password=os.environ.get('MYSQL_PASSWORD') or getpass.getpass('MySQL password: ')
    con=mysql.connector.connect(host=a.host,user=a.user,password=password,database=a.database); cur=con.cursor()
    try:
        for stmt in (ROOT/'sql/mysql_schema.sql').read_text().split(';'):
            if stmt.strip(): cur.execute(stmt)
        with sqlite3.connect(a.sqlite) as src:
            for table in ['players','matches','deliveries','dismissals']:
                reader=src.execute(f'SELECT * FROM {table}'); placeholders=','.join(['%s']*len(reader.description)); n=0
                while rows:=reader.fetchmany(2000): cur.executemany(f'INSERT INTO {table} VALUES ({placeholders})',rows); n+=len(rows)
                print(table,n)
        con.commit()
    finally: cur.close(); con.close()
if __name__=='__main__': main()
