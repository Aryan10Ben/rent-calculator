import json
import os
import sys

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from api.index import app, db

def run_tests():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            
            # Test homepage
            res = client.get('/')
            assert res.status_code == 200
            print("Homepage OK")
            
            # Test Calculate
            payload = {
                'roommates': [
                    {'name': 'Alice', 'percentage': 50},
                    {'name': 'Bob', 'percentage': 50}
                ],
                'expenses': [
                    {'label': 'Rent', 'amount': 1000, 'split_equally': True}
                ],
                'split_mode': 'equal'
            }
            res = client.post('/api/calculate', json=payload)
            assert res.status_code == 200
            data = res.json
            assert data['status'] == 'success'
            calc_id = data['data']['calculation_id']
            print("Calculate OK, id:", calc_id)
            
            # Test PDF export
            res = client.get(f'/export/pdf/{calc_id}')
            assert res.status_code == 200
            assert res.content_type == 'application/pdf'
            print("PDF Export OK")
            
            # Test Excel export
            res = client.get(f'/export/excel/{calc_id}')
            assert res.status_code == 200
            print("Excel Export OK")
            
            # Test History
            res = client.get('/api/history')
            assert res.status_code == 200
            data = res.json
            assert len(data['data']) == 1
            print("History OK")
            
            print("All core flows tested successfully!")

if __name__ == '__main__':
    run_tests()
