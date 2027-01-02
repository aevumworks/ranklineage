import hashlib
from fractions import Fraction
import unittest
from stage_roster_receipt import capture

HEADER='model,stage,phase,episode,warmup_ticks,score\n'

def fixture():
    # A wins full panel but B wins without the first stage. Second stage
    # contains two starts whereas first and third have one.
    values={'A':[[9],[1,1],[2]],'B':[[1],[4,4],[3]],'C':[[1],[4,4],[3]]}
    return [f'{m},{s},{phase},e{i},{i},{n if phase=="post" else 2}'
            for m,stages in values.items()
            for s,starts in enumerate(stages)
            for i,n in enumerate(starts)
            for phase in ('pre','post')]

def run(records):
    data=(HEADER+'\n'.join(records)+'\n').encode()
    return capture(data,hashlib.sha256(data).hexdigest(),'pre','post',Fraction(2))

class StageRosterTest(unittest.TestCase):
    def test_equal_stage_weight_and_competition_ties(self):
        result=run(fixture())
        self.assertEqual(result['matched_pairs'],12)
        self.assertEqual(result['improved'],7)
        self.assertEqual(result['tied'],1)
        self.assertEqual(result['declined'],4)
        full=result['panels'][0]
        self.assertEqual(full['models']['A'],{'rank':1,'score':'8'})
        self.assertEqual(full['models']['B']['rank'],2)
        omitted=result['panels'][1]
        self.assertEqual(omitted['winners'],['B','C'])
        self.assertEqual(omitted['models']['A']['rank'],3)
        self.assertEqual(omitted['models']['B']['score'],'7')
        self.assertEqual(omitted['stage_count'],2)

    def test_row_order(self):
        a,b=run(fixture()),run(list(reversed(fixture())))
        a.pop('input_sha256');b.pop('input_sha256')
        self.assertEqual(a,b)

    def test_missing_duplicate_and_wrong_start(self):
        records=fixture()
        for bad in (records[:-1],records+[records[0]],
                    records[:-1]+[records[-1].replace(',e0,0,',',e0,9,')]):
            with self.subTest(bad=bad[-1]),self.assertRaises(ValueError):
                run(bad)
        # Same phase rosters but different episode/start design for one model.
        unbalanced=[r.replace(',e0,0,',',e8,8,') if r.startswith('A,0,') else r for r in records]
        with self.assertRaises(ValueError):
            run(unbalanced)

    def test_pin_and_phase(self):
        data=(HEADER+'\n'.join(fixture())+'\n').encode()
        with self.assertRaises(ValueError):
            capture(data,'0'*64,'pre','post',Fraction(1))
        with self.assertRaises(ValueError):
            capture(data,hashlib.sha256(data).hexdigest(),'pre','pre',Fraction(1))
