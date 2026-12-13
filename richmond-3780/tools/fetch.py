import sys, pyarrow.fs as fs, pyarrow.parquet as pq, pyarrow as pa
from concurrent.futures import ThreadPoolExecutor
REL='overturemaps-us-west-2/release/2026-11-18.0/theme='
X0,Y0,X1,Y1=30.20,-29.92,30.34,-29.82
s3=fs.S3FileSystem(anonymous=True,region='us-west-2')
def rg_hits(path):
    f=pq.ParquetFile(s3.open_input_file(path))
    md=f.metadata; names=[md.schema.column(i).path for i in range(md.num_columns)]
    idx={n:i for i,n in enumerate(names)}
    hits=[]
    for r in range(md.num_row_groups):
        rg=md.row_group(r)
        def st(n):
            s=rg.column(idx['bbox.'+n]).statistics; return s.min,s.max
        xmin=st('xmin');xmax=st('xmax');ymin=st('ymin');ymax=st('ymax')
        if xmin[0]<=X1 and xmax[1]>=X0 and ymin[0]<=Y1 and ymax[1]>=Y0: hits.append(r)
    return path,hits
def run(theme,out,cols=None):
    files=[x.path for x in s3.get_file_info(fs.FileSelector(REL+theme)) if x.path.endswith('.parquet') or 'part' in x.path]
    with ThreadPoolExecutor(32) as ex: res=list(ex.map(rg_hits,files))
    res=[r for r in res if r[1]]
    print(theme,'files hit',len(res),'rowgroups',sum(len(h) for _,h in res),file=sys.stderr)
    tabs=[]
    for p,h in res:
        f=pq.ParquetFile(s3.open_input_file(p))
        t=f.read_row_groups(h,columns=cols)
        import pyarrow.compute as pc
        bb=t['bbox']
        m=pc.and_(pc.and_(pc.less_equal(pc.struct_field(bb,'xmin'),X1),pc.greater_equal(pc.struct_field(bb,'xmax'),X0)),pc.and_(pc.less_equal(pc.struct_field(bb,'ymin'),Y1),pc.greater_equal(pc.struct_field(bb,'ymax'),Y0)))
        tabs.append(t.filter(m))
    t=pa.concat_tables(tabs) if tabs else None
    print(theme,'rows',t.num_rows if t else 0,file=sys.stderr)
    if t is not None: pq.write_table(t,out)
run(sys.argv[1],sys.argv[2])
