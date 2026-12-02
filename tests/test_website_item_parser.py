"""Native exchange slot regression, independent of the generated snapshot."""
import sys
import unittest
from pathlib import Path
from toolkit.website.item_catalog import extract

class Tables:
    def rows(self, table):
        return {
            'mst_item':[{'ItemId':1},{'ItemId':2},{'ItemId':3}],
            'mst_exchange':[{'ExchangeId':7,'CostItemId1':1,'CostItemId2':2}],
            'mst_exchange_product':[{'ExchangeId':7,'ExchangeProductNo':1,'CostItemIdNumber':2,'CostItemCount':10,'DirectRewardGroupId':8}],
            'mst_direct_reward':[{'DirectRewardGroupId':8,'RewardTypeCode':2,'RewardTargetId':3,'RewardCount':1}],
        }.get(table,[])
    def by_id(self,table,key): return {r[key]:r for r in self.rows(table)}
    def group_by(self,table,key):
        out={}
        for r in self.rows(table): out.setdefault(r[key],[]).append(r)
        return out

class ExchangeSlotTest(unittest.TestCase):
    def test_only_selected_cost_slot_is_used(self):
        result=extract(Tables())
        self.assertNotIn('1',result['Uses'])
        self.assertEqual(result['Uses']['2'][0]['CostItemIdNumber'],2)
        self.assertEqual(result['Acquisitions']['3'][0]['CostItemId'],2)

    def test_enriches_exchange_products_and_mission_metadata(self):
        class RichTables:
            names = (
                'mst_item', 'mst_direct_reward', 'mst_event', 'mst_campaign',
                'mst_exchange', 'mst_exchange_product', 'mst_mission', 'mst_mission_sequence',
                'mst_character_card',
            )
            def rows(self, table):
                return {
                    'mst_item': [
                        {'ItemId': 1, 'ItemName': 'クリスタル'},
                        {'ItemId': 3, 'ItemName': 'コイン'},
                    ],
                    'mst_event': [{'EventId': 9, 'EventTitle': 'Test Event'}],
                    'mst_campaign': [{'CampaignId': 12, 'CampaignTitle': 'Test Campaign'}],
                    'mst_character_card': [{'CharacterCardId': 50, 'CharacterCardName': 'Test Card'}],
                    'mst_exchange': [{
                        'ExchangeId': 4, 'ExchangeName': 'マンスリー', 'ExchangeCategoryCode': 2,
                        'CostItemId1': 1, 'CostItemId2': 0, 'StartTime': '2024-06-01', 'EndTime': '9999-01-01',
                    }],
                    'mst_exchange_product': [
                        {
                            'ExchangeId': 4, 'ExchangeProductNo': 1, 'ProductName': '強化パック',
                            'CostItemIdNumber': 1, 'CostItemCount': 100, 'DirectRewardGroupId': 80,
                            'ProductAllStock': 0, 'ProductMonthStock': 1,
                        },
                        {
                            'ExchangeId': 4, 'ExchangeProductNo': 2, 'ProductName': '',
                            'CostItemIdNumber': 1, 'CostItemCount': 50, 'DirectRewardGroupId': 81,
                            'ProductAllStock': 2, 'ProductMonthStock': 0,
                        },
                    ],
                    'mst_direct_reward': [
                        {'DirectRewardGroupId': 80, 'DirectRewardSequenceNo': 1, 'RewardTypeCode': 2, 'RewardTargetId': 3, 'RewardCount': 500},
                        {'DirectRewardGroupId': 81, 'DirectRewardSequenceNo': 1, 'RewardTypeCode': 1, 'RewardTargetId': 50, 'RewardCount': 1},
                        {'DirectRewardGroupId': 90, 'DirectRewardSequenceNo': 1, 'RewardTypeCode': 2, 'RewardTargetId': 1, 'RewardCount': 10},
                        {'DirectRewardGroupId': 91, 'DirectRewardSequenceNo': 1, 'RewardTypeCode': 2, 'RewardTargetId': 1, 'RewardCount': 5},
                    ],
                    'mst_mission': [
                        {
                            'MissionId': 10, 'MissionDisplayTab': 1, 'SpecialTabTypeCode': 1,
                            'SpecialTabTargetId': 9, 'SpecialStepMissionId': 0,
                            'Description': 'パズルを#回クリアしよう', 'StartTime': '2024-06-01', 'EndTime': '2024-06-15',
                        },
                        {
                            'MissionId': 11, 'MissionDisplayTab': 3, 'SpecialTabTypeCode': 2,
                            'SpecialTabTargetId': 12, 'SpecialStepMissionId': 0,
                            'Description': 'ログインしよう', 'StartTime': '2024-06-01', 'EndTime': '2024-06-15',
                        },
                    ],
                    'mst_mission_sequence': [
                        {'MissionId': 10, 'MissionSequenceNo': 1, 'Border': 5, 'DirectRewardGroupId': 90, 'IsHidden': False, 'OnlyAccounting': False},
                        {'MissionId': 10, 'MissionSequenceNo': 2, 'Border': 0, 'DirectRewardGroupId': 90, 'IsHidden': True, 'OnlyAccounting': True},
                        {'MissionId': 11, 'MissionSequenceNo': 1, 'Border': 1, 'DirectRewardGroupId': 91, 'IsHidden': True, 'OnlyAccounting': False},
                    ],
                }.get(table, [])
            def by_id(self, table, key): return {r[key]: r for r in self.rows(table)}
            def group_by(self, table, key):
                out = {}
                for r in self.rows(table): out.setdefault(r[key], []).append(r)
                return out

        result = extract(RichTables())
        use0, use1 = result['Uses']['1']
        self.assertEqual(use0['ExchangeCategoryCode'], 2)
        self.assertEqual(use0['ProductName'], '強化パック')
        self.assertEqual(use0['ProductMonthStock'], 1)
        self.assertEqual(use0['ProductRewards'][0]['RewardName'], 'コイン')
        self.assertEqual(use1['ProductAllStock'], 2)
        self.assertEqual(use1['ProductRewards'][0]['RewardName'], 'Test Card')

        coin_acq = result['Acquisitions']['3'][0]
        self.assertEqual(coin_acq['CostItemName'], 'クリスタル')
        self.assertEqual(coin_acq['ProductMonthStock'], 1)

        crystal_missions = [r for r in result['Acquisitions']['1'] if r['Kind'] == 'mission_reward']
        self.assertEqual(len(crystal_missions), 2)
        ev_m, camp_m = crystal_missions
        self.assertEqual(ev_m['Description'], 'パズルを5回クリアしよう')
        self.assertEqual(ev_m['RawDescription'], 'パズルを#回クリアしよう')
        self.assertEqual(ev_m['OwnerKind'], 'event')
        self.assertEqual(ev_m['OwnerTitle'], 'Test Event')
        self.assertFalse(ev_m['IsHidden'])
        self.assertEqual(camp_m['OwnerKind'], 'campaign')
        self.assertEqual(camp_m['OwnerTitle'], 'Test Campaign')
        self.assertTrue(camp_m['IsHidden'])

if __name__=='__main__': unittest.main()
