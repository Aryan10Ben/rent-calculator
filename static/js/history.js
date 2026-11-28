
        // Fetch history on load
        document.addEventListener('DOMContentLoaded', async () => {
            const container = document.getElementById('history-container');
            const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
            const loading = document.getElementById('loading-history');
            
            try {
                const res = await fetch('/api/history');
                const data = await res.json();
                
                loading.style.display = 'none';
                
                if (data.status === 'success' && data.data.length > 0) {
                    const totals = new Map();
                    let grand = 0;
                    for (const calc of data.data) {
                        grand += Math.round(calc.total_rent * 100);
                        for (const exp of calc.expenses) {
                            totals.set(exp.label, (totals.get(exp.label) || 0) + Math.round(exp.amount * 100));
                        }
                    }
                    document.getElementById('history-total').textContent = '₹' + (grand / 100).toFixed(2);
                    document.getElementById('history-count').textContent = data.data.length + ' calculations';
                    const chart = document.getElementById('category-chart');
                    const max = [...totals.values()].reduce((max,v)=>Math.max(max,v),1);
                    for (const [name, cents] of [...totals].sort((a,b) => b[1]-a[1])) {
                        const row = document.createElement('div');
                        const label = document.createElement('p');
                        label.textContent = name + ' — ₹' + (cents / 100).toFixed(2);
                        const bar = document.createElement('div');
                        bar.className = 'h-2 rounded bg-indigo-500';
                        bar.style.width = (100*cents/max) + '%';
                        row.append(label, bar);
                        chart.append(row);
                    }
                    data.data.forEach(calc => {
                        const date = new Date(calc.created_at).toLocaleDateString(undefined, {
                            year: 'numeric', month: 'short', day: 'numeric'
                        });
                        
                        const names = calc.roommates.map(r => r.name).join(', ');
                        
                        const card = document.createElement('div');
                        card.className = 'glass-card p-4 animate-fade-in hover:border-primary cursor-pointer transition';
                        card.innerHTML = `
                            <div class="flex justify-between items-start mb-2">
                                <div class="text-sm font-semibold text-gray-500">${date}</div>
                                <div class="font-bold text-lg text-primary">₹${calc.total_rent.toFixed(2)}</div>
                            </div>
                            <div class="text-sm text-gray-800 font-medium mb-1 line-clamp-1">${escapeHTML(names)}</div>
                            <div class="flex justify-between items-center mt-3 pt-3 border-t border-gray-100">
                                <span class="text-xs bg-gray-100 px-2 py-1 rounded text-gray-600 uppercase tracking-wider">${escapeHTML(calc.split_mode)}</span>
                                <div class="space-x-2">
                                    <a href="/export/pdf/${calc.id}" class="text-gray-400 hover:text-red-500 transition" title="Download PDF"><i class="fa-solid fa-file-pdf"></i></a>
                                    <a href="/export/excel/${calc.id}" class="text-gray-400 hover:text-green-500 transition" title="Download Excel"><i class="fa-solid fa-file-excel"></i></a>
                                </div>
                            </div>
                        `;
                        container.appendChild(card);
                    });
                } else {
                    container.innerHTML = `
                        <div class="glass-card p-8 text-center text-gray-500">
                            <i class="fa-solid fa-inbox text-3xl mb-3 text-gray-300"></i>
                            <p>No calculations yet.</p>
                            <a href="/" class="text-primary text-sm font-medium mt-2 inline-block">Go calculate some rent</a>
                        </div>
                    `;
                }
            } catch (err) {
                console.error(err);
                loading.style.display = ''; loading.innerHTML = `<div class="text-red-500">Failed to load history.</div>`;
            }
        });
    