"""
Company Research Tool - Backend Service
Deploy to Vercel, Heroku, or Railway for a permanent solution
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import anthropic
import json
import csv
from io import StringIO

app = Flask(__name__)
CORS(app)

@app.route('/api/research', methods=['POST'])
def research():
    """Research companies endpoint"""
    try:
        data = request.json
        api_key = data.get('api_key', '').strip()
        companies = data.get('companies', [])
        
        if not api_key or not api_key.startswith('sk-ant-'):
            return jsonify({'error': 'Invalid API key'}), 400
        
        if not companies or len(companies) == 0:
            return jsonify({'error': 'No companies provided'}), 400
        
        # Research companies
        results = research_companies(api_key, companies)
        
        # Convert to CSV
        csv_data = generate_csv(results)
        
        return jsonify({
            'success': True,
            'csv': csv_data,
            'count': len(results)
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def research_companies(api_key, companies):
    """Research companies using Anthropic API"""
    client = anthropic.Anthropic(api_key=api_key)
    results = {}
    batch_size = 75
    
    for i in range(0, len(companies), batch_size):
        batch = companies[i:i + batch_size]
        companies_str = "\n".join(f"{j+1}. {name}" for j, name in enumerate(batch))
        
        prompt = f"""Research these {len(batch)} companies. Return ONLY a JSON array with no extra text.

Companies:
{companies_str}

Return format:
[
{{"name":"Company Name","funding":"Series X/IPO/Seed/Private/Unknown","employees":"1000-5000","founder":"Founder Name","founder_linkedin":"https://linkedin.com/in/username","description":"Brief description","city":"City","headquarters":"City, Country"}}
]

Rules: No explanations, code blocks, or preamble. Return ONLY the JSON array."""

        try:
            message = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text.strip()
            
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()
            
            batch_results = json.loads(response_text)
            
            for company_data in batch_results:
                results[company_data.get("name", "")] = {
                    "funding": company_data.get("funding", "Unknown"),
                    "employees": company_data.get("employees", "Unknown"),
                    "founder": company_data.get("founder", "Unknown"),
                    "founder_linkedin": company_data.get("founder_linkedin", "Unknown"),
                    "description": company_data.get("description", "Unknown"),
                    "city": company_data.get("city", "Unknown"),
                    "headquarters": company_data.get("headquarters", "Unknown")
                }
        except Exception as e:
            for company in batch:
                results[company] = {
                    "funding": "Unknown",
                    "employees": "Unknown",
                    "founder": "Unknown",
                    "founder_linkedin": "Unknown",
                    "description": "Unknown",
                    "city": "Unknown",
                    "headquarters": "Unknown"
                }
    
    return results

def generate_csv(results):
    """Generate CSV from results"""
    output = StringIO()
    fieldnames = ["Company Name", "Funding Status", "Employee Count", "Founder Name", 
                 "Founder LinkedIn", "Company Description", "City", "Headquarters"]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    
    writer.writeheader()
    for company_name, data in results.items():
        writer.writerow({
            "Company Name": company_name,
            "Funding Status": data.get("funding", "Unknown"),
            "Employee Count": data.get("employees", "Unknown"),
            "Founder Name": data.get("founder", "Unknown"),
            "Founder LinkedIn": data.get("founder_linkedin", "Unknown"),
            "Company Description": data.get("description", "Unknown"),
            "City": data.get("city", "Unknown"),
            "Headquarters": data.get("headquarters", "Unknown")
        })
    
    return output.getvalue()

@app.route('/', methods=['GET'])
def index():
    """Serve the frontend"""
    return HTML_FRONTEND

HTML_FRONTEND = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Company Research Tool</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif; background: #f5f5f5; padding: 20px; }
        .container { max-width: 700px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        h1 { color: #1a73e8; margin-bottom: 10px; font-size: 28px; }
        .subtitle { color: #666; margin-bottom: 30px; font-size: 14px; }
        .form-group { margin-bottom: 25px; }
        label { display: block; font-weight: 500; margin-bottom: 8px; color: #333; font-size: 14px; }
        input[type="password"], textarea { width: 100%; padding: 12px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; font-family: monospace; }
        textarea { resize: vertical; min-height: 100px; font-family: monospace; }
        input:focus, textarea:focus { outline: none; border-color: #1a73e8; box-shadow: 0 0 0 3px rgba(26,115,232,0.1); }
        .info-box { background: #e8f5e9; border-left: 4px solid #4caf50; padding: 15px; margin-bottom: 20px; border-radius: 4px; font-size: 13px; color: #2e7d32; }
        .stats { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 15px; margin-bottom: 20px; }
        .stat { background: #f0f7ff; padding: 15px; border-radius: 4px; border-left: 3px solid #1a73e8; text-align: center; }
        .stat-label { color: #666; font-size: 12px; margin-bottom: 5px; }
        .stat-value { font-size: 20px; font-weight: bold; color: #1a73e8; }
        button { padding: 14px; background: #1a73e8; color: white; border: none; border-radius: 4px; font-size: 16px; font-weight: 500; cursor: pointer; width: 100%; }
        button:hover { background: #1558b0; }
        button:disabled { background: #ccc; cursor: not-allowed; }
        .progress { display: none; margin-top: 20px; }
        .progress-text { font-size: 14px; color: #666; margin-bottom: 10px; }
        .progress-bar { width: 100%; height: 4px; background: #e0e0e0; border-radius: 2px; overflow: hidden; }
        .progress-fill { height: 100%; background: #1a73e8; width: 0%; transition: width 0.3s; }
        .success { display: none; background: #e8f5e9; border: 1px solid #4caf50; padding: 15px; border-radius: 4px; margin-top: 20px; }
        .success.show { display: block; }
        .success-text { color: #2e7d32; font-size: 14px; margin-bottom: 10px; }
        .download-btn { background: #4caf50; color: white; padding: 10px 20px; border-radius: 4px; border: none; cursor: pointer; font-size: 14px; width: auto; }
        .download-btn:hover { background: #388e3c; }
        .error { display: none; background: #ffebee; border: 1px solid #f44336; padding: 15px; border-radius: 4px; margin-top: 20px; color: #c62828; }
        .error.show { display: block; }
        small { display: block; margin-top: 5px; color: #999; }
        .tabs { display: flex; gap: 10px; margin-bottom: 20px; border-bottom: 1px solid #ddd; }
        .tab { padding: 12px 20px; cursor: pointer; border-bottom: 2px solid transparent; color: #666; font-weight: 500; }
        .tab.active { color: #1a73e8; border-bottom-color: #1a73e8; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Company Research Tool</h1>
        <p class="subtitle">Upload your company list and get instant research</p>
        
        <div class="form-group">
            <label for="apiKey">Your Anthropic API Key *</label>
            <input type="password" id="apiKey" placeholder="sk-ant-v0-..." />
            <small>Get your key at <a href="https://console.anthropic.com/" target="_blank" style="color: #1a73e8;">console.anthropic.com/api-keys</a></small>
        </div>

        <div class="form-group">
            <label>Your Companies *</label>
            <div class="tabs">
                <div class="tab active" onclick="switchTab('paste')">Paste List</div>
                <div class="tab" onclick="switchTab('upload')">Upload File</div>
            </div>

            <div id="paste" class="tab-content active">
                <textarea id="companyList" placeholder="Paste company names here, one per line&#10;Example:&#10;Apple&#10;Google&#10;Microsoft"></textarea>
            </div>

            <div id="upload" class="tab-content">
                <input type="file" id="fileInput" accept=".xlsx,.xls,.txt,.csv" onchange="handleFileUpload(event)" />
                <small style="margin-top: 10px;">Supports Excel (.xlsx) and text files (.txt, .csv)</small>
            </div>
        </div>

        <div class="info-box">
            ✓ Funding Status | ✓ Employee Count | ✓ Founder Name | ✓ Founder LinkedIn | ✓ Description | ✓ City | ✓ Headquarters
        </div>

        <div class="stats">
            <div class="stat">
                <div class="stat-label">Companies</div>
                <div class="stat-value" id="companyCount">0</div>
            </div>
            <div class="stat">
                <div class="stat-label">Est. Cost</div>
                <div class="stat-value" id="estCost">~$0</div>
            </div>
            <div class="stat">
                <div class="stat-label">Est. Time</div>
                <div class="stat-value" id="estTime">2-3 min</div>
            </div>
        </div>

        <button onclick="startResearch()" id="submitBtn">Start Research</button>

        <div class="progress" id="progress">
            <div class="progress-text" id="progressText">Processing...</div>
            <div class="progress-bar">
                <div class="progress-fill" id="progressFill"></div>
            </div>
        </div>

        <div class="success" id="success">
            <div class="success-text">✓ Research complete! Your Excel file is ready.</div>
            <button class="download-btn" onclick="downloadCSV()">📥 Download Results (CSV)</button>
        </div>

        <div class="error" id="error"></div>
    </div>

    <script src="https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.min.js"></script>
    <script>
        let companies = [];
        let csvData = null;

        function switchTab(tab) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById(tab).classList.add('active');
            updateStats();
        }

        async function handleFileUpload(event) {
            const file = event.target.files[0];
            if (!file) return;

            try {
                if (file.name.endsWith('.txt') || file.name.endsWith('.csv')) {
                    const text = await file.text();
                    companies = text.split('\\n').map(line => line.trim()).filter(line => line && line.toLowerCase() !== 'company' && line.toLowerCase() !== 'company name');
                } else if (file.name.endsWith('.xlsx') || file.name.endsWith('.xls')) {
                    const arrayBuffer = await file.arrayBuffer();
                    const workbook = XLSX.read(arrayBuffer, { type: 'array' });
                    const worksheet = workbook.Sheets[workbook.SheetNames[0]];
                    const data = XLSX.utils.sheet_to_json(worksheet, { header: 1 });
                    companies = data.flat().map(cell => String(cell).trim()).filter(cell => cell && cell.toLowerCase() !== 'company' && cell.toLowerCase() !== 'company name');
                }
                updateStats();
            } catch (error) {
                showError('Failed to read file: ' + error.message);
            }
        }

        document.getElementById('companyList').addEventListener('input', function() {
            companies = this.value.split('\\n').map(line => line.trim()).filter(line => line && line.toLowerCase() !== 'company' && line.toLowerCase() !== 'company name');
            updateStats();
        });

        function updateStats() {
            document.getElementById('companyCount').textContent = companies.length;
            document.getElementById('estCost').textContent = '~$' + ((companies.length * 0.00004).toFixed(2));
            document.getElementById('estTime').textContent = companies.length > 100 ? '3-5 min' : '2-3 min';
        }

        async function startResearch() {
            const apiKey = document.getElementById('apiKey').value.trim();
            
            if (!apiKey) {
                showError('❌ Please enter your API key');
                return;
            }
            
            if (!apiKey.startsWith('sk-ant-')) {
                showError('❌ API key should start with "sk-ant-"');
                return;
            }

            if (companies.length === 0) {
                showError('❌ Please add at least one company');
                return;
            }

            document.getElementById('submitBtn').disabled = true;
            document.getElementById('progress').style.display = 'block';
            document.getElementById('error').classList.remove('show');
            document.getElementById('success').classList.remove('show');

            try {
                document.getElementById('progressText').textContent = 'Researching companies...';
                document.getElementById('progressFill').style.width = '50%';

                const response = await fetch('/api/research', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ api_key: apiKey, companies: companies })
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.error || 'Research failed');
                }

                const result = await response.json();
                csvData = result.csv;
                
                document.getElementById('progressFill').style.width = '100%';
                document.getElementById('progressText').textContent = 'Complete!';
                document.getElementById('success').classList.add('show');
            } catch (error) {
                showError('❌ ' + error.message);
            } finally {
                document.getElementById('submitBtn').disabled = false;
                document.getElementById('progress').style.display = 'none';
            }
        }

        function showError(msg) {
            const errorDiv = document.getElementById('error');
            errorDiv.textContent = msg;
            errorDiv.classList.add('show');
        }

        function downloadCSV() {
            if (!csvData) return;
            
            const blob = new Blob([csvData], { type: 'text/csv' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'company_research_results.csv';
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        }
    </script>
</body>
</html>
"""

if __name__ == '__main__':
    app.run(debug=True)
