import unittest
from progression_partition import audit

class TestPartition(unittest.TestCase):
    def test_big_disjoint(self):
        n=10**100;r=audit([dict(id=f's{i}',range=[i,n,8]) for i in range(8)]);self.assertTrue(r['disjoint']);self.assertEqual(r['unique_members'],n)
    def test_duplicate_shard(self):
        n=10**100;r=audit([dict(id='a',range=[0,n,2]),dict(id='b',range=[0,n,3]),dict(id='c',range=[1,n,2])]);self.assertFalse(r['disjoint']);self.assertIsNone(r['unique_members']);self.assertEqual(len(r['overlaps']),2);self.assertEqual(r['overlaps'][0]['intersection']['first'],0)
    def test_small_reference(self):
        shards=[dict(id=str(i),range=[i,17,4]) for i in range(9)];r=audit(shards)
        expected={frozenset((a['id'],b['id'])):sorted(set(range(*a['range']))&set(range(*b['range']))) for i,a in enumerate(shards) for b in shards[i+1:]};expected={k:v for k,v in expected.items() if v}
        self.assertEqual({frozenset((x['first_shard'],x['second_shard'])):x['intersection']['count'] for x in r['overlaps']},{k:len(v) for k,v in expected.items()})
