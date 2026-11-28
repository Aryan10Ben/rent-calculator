document.addEventListener('DOMContentLoaded', () => {
    let splitMode = 'equal'; // 'equal' or 'custom'
    const roommatesContainer = document.getElementById('roommates-container');
    const expensesContainer = document.getElementById('expenses-container');
    
    // UI Elements
    const btnModeEqual = document.getElementById('mode-equal');
    const btnModeCustom = document.getElementById('mode-custom');
    const btnModeWeighted = document.getElementById('mode-weighted');
    const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const btnAddRoommate = document.getElementById('add-roommate-btn');
    const btnAddExpense = document.getElementById('add-expense-btn');
    const btnAddElectricity = document.getElementById('add-electricity-btn');
    const btnCalculate = document.getElementById('calculate-btn');
    const btnReset = document.getElementById('reset-btn');
    const errorMsg = document.getElementById('error-message');
    
    // Results Elements
    const resultsContainer = document.getElementById('results-container');
    const emptyState = document.getElementById('results-empty-state');
    const roommateResults = document.getElementById('roommate-results');
    const grandTotal = document.getElementById('grand-total');
    const exportActions = document.getElementById('export-actions');
    const discrepancyNote = document.getElementById('discrepancy-note');

    // Init
    addRoommate();
    addRoommate();
    addExpense('Rent', true); // Default first expense

    // Event Listeners
    btnModeEqual.addEventListener('click', () => setSplitMode('equal'));
    btnModeCustom.addEventListener('click', () => setSplitMode('custom'));
    btnModeWeighted.addEventListener('click', () => setSplitMode('weighted'));
    btnAddRoommate.addEventListener('click', () => addRoommate());
    btnAddExpense.addEventListener('click', () => addExpense());
    btnAddElectricity.addEventListener('click', () => addElectricityExpense());
    btnCalculate.addEventListener('click', calculateSplit);
    btnReset.addEventListener('click', resetForm);

    function setSplitMode(mode) {
        splitMode = mode;
        for (const [key, button] of [['equal',btnModeEqual],['custom',btnModeCustom],['weighted',btnModeWeighted]]) {
            const active = key === mode;
            button.classList.toggle('bg-white', active);
            button.classList.toggle('shadow-sm', active);
            button.classList.toggle('text-primary', active);
            button.classList.toggle('text-gray-500', !active);
            button.setAttribute('aria-pressed', String(active));
        }
        document.querySelectorAll('.custom-pct-input').forEach(el => el.classList.toggle('hidden', mode === 'equal'));
        document.querySelectorAll('.share-unit').forEach(el => el.textContent = mode === 'weighted' ? '×' : '%');
        document.querySelectorAll('.roommate-pct').forEach(el => { el.max = mode === 'weighted' ? '1000000000' : '100'; });
    }

    function addRoommate(name = '') {
        const div = document.createElement('div');
        div.className = 'flex items-center space-x-3 roommate-row animate-fade-in';
        div.innerHTML = `
            <div class="flex-grow">
                <input type="text" aria-label="Roommate name" placeholder="Roommate Name" value="${escapeHTML(name)}" class="input-field roommate-name" required>
            </div>
            <div class="w-24 custom-pct-input ${splitMode === 'equal' ? 'hidden' : ''}">
                <div class="relative">
                    <input type="number" placeholder="0" min="0" max="${splitMode === 'weighted' ? 1000000000 : 100}" step="any" aria-label="Roommate share" class="input-field pr-6 roommate-pct">
                    <div class="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none text-gray-500 share-unit">${splitMode === 'weighted' ? '×' : '%'}</div>
                </div>
            </div>
            <button class="text-gray-400 hover:text-red-500 transition remove-btn" title="Remove Roommate">
                <i class="fa-solid fa-trash"></i>
            </button>
        `;
        
        div.querySelector('.remove-btn').addEventListener('click', () => {
            if (roommatesContainer.children.length > 2) {
                div.remove();
            } else {
                showError("You need at least 2 roommates.");
            }
        });
        
        roommatesContainer.appendChild(div);
    }

    function addExpense(label = '', required = false) {
        const div = document.createElement('div');
        div.className = 'bg-white border border-gray-100 rounded-lg p-4 shadow-sm expense-row animate-fade-in relative group';
        div.innerHTML = `
            ${!required ? `
            <button class="absolute -top-2 -right-2 bg-white border border-gray-200 text-gray-400 hover:text-red-500 rounded-full w-6 h-6 flex items-center justify-center opacity-0 group-hover:opacity-100 transition shadow-sm remove-btn">
                <i class="fa-solid fa-times text-xs"></i>
            </button>
            ` : ''}
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                    <label class="block text-xs font-medium text-gray-500 mb-1">Expense Label</label>
                    <input type="text" aria-label="Expense label" placeholder="e.g. Rent, WiFi" value="${escapeHTML(label)}" class="input-field expense-label" required>
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-500 mb-1">Amount (₹)</label>
                    <div class="relative">
                        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-gray-500">₹</div>
                        <input type="number" aria-label="Expense amount" placeholder="0.00" step="0.01" min="0" class="input-field pl-8 expense-amount" required>
                    </div>
                </div>
            </div>
            <div class="mt-3 flex items-center">
                <label class="flex items-center cursor-pointer">
                    <div class="relative">
                        <input type="checkbox" class="sr-only toggle-checkbox expense-equally">
                        <div class="block bg-gray-200 w-10 h-6 rounded-full toggle-label transition"></div>
                        <div class="dot absolute left-1 top-1 bg-white w-4 h-4 rounded-full transition"></div>
                    </div>
                    <div class="ml-3 text-xs font-medium text-gray-600">Split this equally (ignores custom %)</div>
                </label>
            </div>
        `;
        
        if (!required) {
            div.querySelector('.remove-btn').addEventListener('click', () => div.remove());
        }

        // Handle toggle switch animation
        const checkbox = div.querySelector('.expense-equally');
        const dot = div.querySelector('.dot');
        const bg = div.querySelector('.toggle-label');
        checkbox.addEventListener('change', (e) => {
            if(e.target.checked) {
                dot.style.transform = 'translateX(100%)';
                bg.classList.replace('bg-gray-200', 'bg-primary');
            } else {
                dot.style.transform = 'translateX(0)';
                bg.classList.replace('bg-primary', 'bg-gray-200');
            }
        });

        expensesContainer.appendChild(div);
    }

    function addElectricityExpense() {
        const div = document.createElement('div');
        div.className = 'bg-white border border-gray-100 rounded-lg p-4 shadow-sm expense-row animate-fade-in relative group border-orange-200';
        div.innerHTML = `
            <button class="absolute -top-2 -right-2 bg-white border border-gray-200 text-gray-400 hover:text-red-500 rounded-full w-6 h-6 flex items-center justify-center opacity-0 group-hover:opacity-100 transition shadow-sm remove-btn">
                <i class="fa-solid fa-times text-xs"></i>
            </button>
            
            <div class="flex items-center mb-2">
                <i class="fa-solid fa-bolt text-orange-400 mr-2"></i>
                <span class="font-medium text-sm text-gray-700">Electricity Calculation</span>
                <input type="hidden" class="expense-label" value="Electricity">
            </div>

            <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div class="col-span-2">
                    <label class="block text-xs font-medium text-gray-500 mb-1">Units Consumed</label>
                    <input type="number" placeholder="e.g. 150" class="input-field elec-units" required>
                </div>
                <div class="col-span-2">
                    <label class="block text-xs font-medium text-gray-500 mb-1">Rate per Unit (₹)</label>
                    <div class="relative">
                        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-gray-500">₹</div>
                        <input type="number" placeholder="0.00" step="0.01" class="input-field pl-8 elec-rate" required>
                    </div>
                </div>
            </div>
            
            <div class="mt-3 flex justify-between items-center bg-gray-50 p-2 rounded">
                <span class="text-xs text-gray-500">Calculated Total:</span>
                <span class="font-bold text-gray-800 elec-total-display">₹0.00</span>
                <input type="hidden" class="expense-amount elec-total-val" value="0">
            </div>
            
            <div class="mt-2 flex items-center hidden">
                <input type="checkbox" class="expense-equally" checked>
            </div>
        `;

        const unitsInput = div.querySelector('.elec-units');
        const rateInput = div.querySelector('.elec-rate');
        const totalDisplay = div.querySelector('.elec-total-display');
        const totalVal = div.querySelector('.elec-total-val');

        function updateElecTotal() {
            const u = parseFloat(unitsInput.value) || 0;
            const r = parseFloat(rateInput.value) || 0;
            const t = u >= 0 && r >= 0 ? u * r : -1;
            totalDisplay.textContent = '₹' + t.toFixed(2);
            totalVal.value = t.toFixed(2);
        }

        unitsInput.addEventListener('input', updateElecTotal);
        rateInput.addEventListener('input', updateElecTotal);
        
        div.querySelector('.remove-btn').addEventListener('click', () => div.remove());
        expensesContainer.appendChild(div);
    }

    function showError(msg) {
        errorMsg.textContent = msg;
        errorMsg.classList.remove('hidden');
        setTimeout(() => errorMsg.classList.add('hidden'), 5000);
    }

    async function calculateSplit() {
        errorMsg.classList.add('hidden');
        
        // Collect Roommates
        const roommates = [];
        let totalPct = 0;
        const rmRows = document.querySelectorAll('.roommate-row');
        
        for (let row of rmRows) {
            const name = row.querySelector('.roommate-name').value.trim();
            if (!name) return showError("All roommates must have a name.");
            
            let pct = null;
            if (splitMode !== 'equal') {
                pct = row.querySelector('.roommate-pct').value;
                if (pct === '' || !Number.isFinite(Number(pct)) || Number(pct) < 0) return showError('Enter valid nonnegative shares.');
                totalPct += Number(pct);
            }
            
            roommates.push({ name, percentage: pct });
        }

        if (splitMode === 'custom' && Math.abs(totalPct - 100) > 0.01) {
            return showError(`Custom percentages must sum to 100%. Currently at ${totalPct}%.`);
        }

        // Collect Expenses
        const expenses = [];
        const expRows = document.querySelectorAll('.expense-row');
        
        for (let row of expRows) {
            const label = row.querySelector('.expense-label').value.trim() || 'Unnamed Expense';
            const amount = row.querySelector('.expense-amount').value;
            if (row.querySelector('.elec-units') && (row.querySelector('.elec-units').value==='' || row.querySelector('.elec-rate').value==='' || Number(row.querySelector('.elec-units').value)<0 || Number(row.querySelector('.elec-rate').value)<0)) return showError('Enter valid electricity units and rate.');
            if (amount !== '' && (!Number.isFinite(Number(amount)) || Number(amount) < 0)) return showError('Enter valid nonnegative expenses.');
            const equallyInput = row.querySelector('.expense-equally');
            const split_equally = equallyInput ? equallyInput.checked : false;
            
            if (Number(amount) > 0) {
                expenses.push({ label, amount, split_equally });
            }
        }

        if (expenses.length === 0) {
            return showError("Please add at least one valid expense.");
        }

        // Fetch
        const originalBtnText = btnCalculate.innerHTML;
        btnCalculate.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-2"></i> Calculating...';
        btnCalculate.disabled = true;

        try {
            const response = await fetch('/api/calculate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': decodeURIComponent(document.cookie.split("; ").find(c=>c.startsWith("rc_csrf="))?.split("=")[1]||"") },
                body: JSON.stringify({ roommates, expenses, split_mode: splitMode })
            });
            
            const result = await response.json();
            
            if (result.status === 'success') {
                renderResults(result.data);
            } else {
                showError(result.message || "An error occurred during calculation.");
            }
        } catch (err) {
            showError("Failed to connect to the server.");
        } finally {
            btnCalculate.innerHTML = originalBtnText;
            btnCalculate.disabled = false;
        }
    }

    function renderResults(data) {
        emptyState.classList.add('hidden');
        resultsContainer.classList.remove('hidden');
        
        grandTotal.textContent = '₹' + data.total_actual.toFixed(2);
        
        if (Math.abs(data.discrepancy) <= 0.01) {
            discrepancyNote.classList.remove('hidden');
        } else {
            discrepancyNote.classList.add('hidden');
        }

        roommateResults.innerHTML = '';
        
        Object.keys(data.roommates).forEach((name, i) => {
            const rm = data.roommates[name];
            
            // Randomish color for avatar based on index
            const colors = ['bg-indigo-500', 'bg-purple-500', 'bg-pink-500', 'bg-red-500', 'bg-orange-500', 'bg-green-500'];
            const colorClass = colors[i % colors.length];
            const initial = name.charAt(0).toUpperCase();

            const div = document.createElement('div');
            div.className = 'flex items-center justify-between p-3 border border-gray-100 rounded-lg hover:border-gray-200 transition';
            
            let breakdownHtml = rm.breakdown.map(b => `<div class="text-xs text-gray-500 flex justify-between"><span>${escapeHTML(b.label)}:</span> <span>₹${b.amount.toFixed(2)}</span></div>`).join('');
            
            div.innerHTML = `
                <div class="flex items-center">
                    <div class="w-10 h-10 rounded-full ${colorClass} text-white flex items-center justify-center font-bold mr-3 shadow-sm">
                        ${escapeHTML(initial)}
                    </div>
                    <div>
                        <div class="font-bold text-gray-900">${escapeHTML(name)}</div>
                        <div class="text-xs text-gray-400">${splitMode !== 'equal' ? `${Number(rm.percentage).toFixed(2)}% share` : 'Equal share'}</div>
                    </div>
                </div>
                <div class="text-right group relative cursor-help">
                    <div class="font-bold text-lg text-primary">₹${rm.total.toFixed(2)}</div>
                    
                    <!-- Tooltip for breakdown -->
                    <div class="absolute right-0 bottom-full mb-2 w-48 bg-white border border-gray-200 p-2 rounded shadow-lg opacity-0 group-hover:opacity-100 transition pointer-events-none z-10">
                        <div class="text-xs font-bold mb-1 border-b pb-1">Breakdown</div>
                        ${breakdownHtml}
                    </div>
                </div>
            `;
            roommateResults.appendChild(div);
        });

        // Set Export links
        exportActions.innerHTML = `
            <a href="/export/pdf/${data.calculation_id}" target="_blank" class="flex items-center justify-between p-3 bg-gray-50 rounded hover:bg-gray-100 transition group">
                <span class="font-medium text-gray-700 flex items-center"><i class="fa-solid fa-file-pdf text-red-500 mr-2 w-5"></i> Download PDF</span>
                <i class="fa-solid fa-arrow-right text-gray-400 group-hover:text-primary transition"></i>
            </a>
            <a href="/export/excel/${data.calculation_id}" target="_blank" class="flex items-center justify-between p-3 bg-gray-50 rounded hover:bg-gray-100 transition group">
                <span class="font-medium text-gray-700 flex items-center"><i class="fa-solid fa-file-excel text-green-500 mr-2 w-5"></i> Download Excel</span>
                <i class="fa-solid fa-arrow-right text-gray-400 group-hover:text-primary transition"></i>
            </a>
        `;
        
        // Scroll to results on mobile
        if (window.innerWidth < 1024) {
            resultsContainer.scrollIntoView({ behavior: 'smooth' });
        }
    }

    function resetForm() {
        roommatesContainer.innerHTML = '';
        expensesContainer.innerHTML = '';
        addRoommate();
        addRoommate();
        addExpense('Rent', true);
        
        setSplitMode('equal');
        
        emptyState.classList.remove('hidden');
        resultsContainer.classList.add('hidden');
        errorMsg.classList.add('hidden');
    }
});
