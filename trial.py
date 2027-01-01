"""Reproduce report Table 17, 100 local reads and 25 last-seat trials."""
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from time import perf_counter
from pathlib import Path
from qa import approve_result
from verify import running, read, write, message, request

if __name__=='__main__':
    with TemporaryDirectory() as folder, running(Path(folder)) as address:
        rid='S01-CSE210'
        write(address,'S01','register',code='CSE210')
        write(address,'I01','submit',id=rid,version=1,mark=78)
        write(address,'R01','return',id=rid,version=2,reason='Please check the laboratory total.')
        write(address,'I01','submit',id=rid,version=3,mark=82)
        before=read(address,'R01')
        write(address,'R01','publish',409,id=rid,version=2)
        assert before==read(address,'R01')
        approve_result(address,rid,4)
        write(address,'R01','publish',id=rid,version=4)
        assert read(address,'S01')['rows'][0]['mark']==82 and not read(address,'S02')['rows']
        assert [e['version'] for e in read(address,'R01')['events']]==[5,4,3,2,1]
        print('PASS 78 returned, 82 submitted, v2 refused and v4 published as v5. Five events.')
        times=[]
        for _ in range(100):
            start=perf_counter()
            read(address,'S01')
            times.append((perf_counter()-start)*1000)
        print(f'100 sequential localhost student reads. 95th sorted time {sorted(times)[94]:.2f} ms.')
        with ThreadPoolExecutor(2) as pool:
            for _ in range(25):
                write(address,'R01','reset')
                cmds=[message(read(address,actor),'register',code='CSE210') for actor in ['S01','S02']]
                codes=list(pool.map(lambda c:request(address,c,None)[0],cmds))
                reg=read(address,'R01')
                assert sorted(codes)==[200,409] and len(reg['rows'])==len(reg['events'])==1
        print('PASS 25 paired seat trials each yielded one success, one conflict and one event.')
