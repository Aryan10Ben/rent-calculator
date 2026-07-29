def calculate_splits(roommates_data, expenses_data, split_mode):
    """
    Calculate the total owed per roommate based on expenses and split mode.
    
    :param roommates_data: List of dicts [{'name': 'Alice', 'percentage': 40.0}, ...]
    :param expenses_data: List of dicts [{'label': 'Rent', 'amount': 1000.0, 'split_equally': False}, ...]
    :param split_mode: 'equal' or 'custom'
    :return: dict mapping roommate name to total owed and breakdown
    """
    num_roommates = len(roommates_data)
    if num_roommates == 0:
        raise ValueError("At least one roommate is required")
    
    if split_mode == 'custom':
        total_percentage = sum(float(r.get('percentage', 0) or 0) for r in roommates_data)
        if abs(total_percentage - 100.0) > 0.01:
            raise ValueError(f"Custom percentages must sum to 100. Currently: {total_percentage}%")
    
    results = {
        r['name']: {
            'total': 0.0,
            'breakdown': [],
            'percentage': float(r.get('percentage', 100.0 / num_roommates) or (100.0 / num_roommates)) if split_mode == 'custom' else (100.0 / num_roommates)
        }
        for r in roommates_data
    }
    
    for exp in expenses_data:
        amount = float(exp['amount'])
        label = exp['label']
        split_equally = exp.get('split_equally', False)
        
        for name, data in results.items():
            if split_mode == 'equal' or split_equally:
                share = amount / num_roommates
            else:
                share = amount * (data['percentage'] / 100.0)
            
            # Round to 2 decimal places
            share = round(share, 2)
            data['total'] += share
            data['breakdown'].append({
                'label': label,
                'amount': share
            })
            
    # Fix any rounding discrepancies (e.g. 100/3 = 33.33 * 3 = 99.99)
    # We add the remaining cents to the first roommate for simplicity, 
    # but since it's just individual rounding, the sum might be off by a few cents from the absolute total.
    # We will compute the absolute total and add a note if there's a discrepancy.
    
    for name in results:
        results[name]['total'] = round(results[name]['total'], 2)
        
    total_calculated = sum(d['total'] for d in results.values())
    total_actual = sum(float(e['amount']) for e in expenses_data)
    
    discrepancy = round(total_actual - total_calculated, 2)
    
    return {
        'roommates': results,
        'discrepancy': discrepancy,
        'total_actual': total_actual
    }
