"""Actual SQLAlchemy join pagination with invented library data; no server."""
import json
from sqlalchemy import Column,ForeignKey,Integer,String,create_engine,func
from sqlalchemy.orm import declarative_base,Session
from page_roster_receipt import inspect

Base=declarative_base()
class Book(Base):
    __tablename__="book"
    id=Column(Integer,primary_key=True)
class Label(Base):
    __tablename__="label"
    id=Column(Integer,primary_key=True)
    book=Column(Integer,ForeignKey("book.id"))
    kind=Column(String)
    name=Column(String)

def replay(trial=False):
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    values={f:{i:[f"{f}-{(i+j*7)%11:02d}" for j in range(i%4)] for i in range(1,31)} for f in ["tag","author"]}
    with Session(engine) as session:
        session.add_all([Book(id=i) for i in range(1,31)])
        session.add_all([Label(book=i,kind=f,name=name) for f,books in values.items() for i,names in books.items() for name in names])
        session.commit();rows=[]
        for f,books in values.items():
            for desc in (False,True):
                named=[(i,(max if desc else min)(n)) for i,n in books.items() if n]
                named.sort(key=lambda pair:pair[0]);named.sort(key=lambda pair:pair[1],reverse=desc)
                approved=[str(i) for i,_ in named]+[str(i) for i,n in books.items() if not n]
                base=session.query(Book).outerjoin(Label,(Label.book==Book.id)&(Label.kind==f))
                label_order=Label.name.desc() if desc else Label.name.asc()
                legacy=base.order_by(Label.name.is_(None),label_order,Book.id)
                aggregate=(func.max if desc else func.min)(Label.name)
                grouped=base.group_by(Book.id).order_by(aggregate.is_(None),aggregate.desc() if desc else aggregate.asc(),Book.id)
                for limit in (3,7,10,30):
                    def pages(query):
                        return [{"offset":off,"total":30,"ids":[str(b.id) for b in query.offset(off).limit(limit).all()]}
                                for off in range(0,30,limit)]
                    plan={"ids":approved,"limit":limit}
                    old_pages=pages(legacy);new_pages=pages(grouped)
                    if trial and f=="tag" and not desc and limit==7:
                        return {"plan":plan,"legacy":old_pages,"grouped":new_pages}
                    old=inspect(plan,old_pages);new=inspect(plan,new_pages)
                    assert new["matched"]
                    rows.append(dict(field=f,descending=desc,limit=limit,legacy_match=old["matched"],
                                     missing=len(old["missing_ids"]),duplicate=len(old["duplicate_ids"]),
                                     delivered_rows=old["delivered_rows"],grouped_match=new["matched"]))
        return rows
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--trial",action="store_true")
    print(json.dumps(replay(p.parse_args().trial),sort_keys=True,indent=2))
