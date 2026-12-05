const files = { 
    sap: null, vendor: null, master: null 
}; 
const $ = id => document.getElementById(id); let uploaded = false;

function showMessage(msg, type = 'info') { 
    const box = $('message'); 
    box.textContent = msg; 
    box.className = 'message' + (msg ? ' show ' + type : '') 
}
function validExcel(file) {
     return file && /\.(xlsx|xls)$/i.test(file.name)
    }
function updateReady() {
     const ready = !!(files.sap && files.vendor); 
     $('run-btn').disabled = !ready; 
     $('processing-text').textContent = ready ? 'Both files selected. Click Run Pipeline.' : 'Please upload both SAP and vendor files.'; 
     if (ready) { $('processing-pill').textContent = '● Ready'; 
        $('processing-pill').className = 'pill' }
    }
function setFile(type, file) { if (!file) return; if (!validExcel(file)) { showMessage('Please select an Excel file (.xlsx or .xls).', 'error'); return } files[type] = file; $(type + '-name').textContent = 'Selected: ' + file.name; $(type + '-check').classList.add('active'); uploaded = false; $('download-btn').classList.remove('enabled'); updateReady(); showMessage('File selected. Upload the files before running the pipeline.', 'info') }
['sap', 'vendor'].forEach(type => { $(type + '-file').addEventListener('change', e => setFile(type, e.target.files[0])); const zone = $(type + '-drop');['dragenter', 'dragover'].forEach(evt => zone.addEventListener(evt, e => { e.preventDefault(); zone.classList.add('drag') }));['dragleave', 'drop'].forEach(evt => zone.addEventListener(evt, e => { e.preventDefault(); zone.classList.remove('drag') })); zone.addEventListener('drop', e => setFile(type, e.dataTransfer.files[0])) });
$('product-master-file').addEventListener('change', e => { files.master = e.target.files[0] || null; $('master-name').textContent = files.master ? 'Selected: ' + files.master.name : 'No file selected'; if (files.master && !validExcel(files.master)) { files.master = null; showMessage('Product Master must be an Excel file.', 'error') } });
$('vendor-select').addEventListener('change', () => { const label = $('vendor-select').selectedOptions[0].textContent; $('vendor-title').textContent = label + ' File'; $('vendor-name').textContent = ''; files.vendor = null; $('vendor-file').value = ''; $('vendor-check').classList.remove('active'); uploaded = false; $('download-btn').classList.remove('enabled'); updateReady(); showMessage('Vendor changed to ' + label + '. Select the matching vendor file.', 'info') });
async function upload() { const form = new FormData(); form.append('vendor_name', $('vendor-select').value); form.append('sap_file', files.sap); form.append('vendor_file', files.vendor); if (files.master) form.append('product_master_file', files.master); const response = await fetch('/upload', { method: 'POST', body: form }); const data = await response.json(); if (!response.ok) throw Object.assign(new Error(data.message || 'Upload failed'), { data }); uploaded = !!data.success; return data }
$('run-btn').addEventListener('click', async () => { if (!files.sap || !files.vendor) return; const btn = $('run-btn'); btn.disabled = true; btn.textContent = 'Uploading...'; $('download-btn').classList.remove('enabled'); $('completed-pill').textContent = '● Pending'; $('completed-pill').className = 'pill'; $('processing-pill').textContent = '● Uploading'; $('spinner').style.display = 'block'; $('processing-text').textContent = 'Uploading files and preparing the selected vendor pipeline...'; showMessage('', 'info'); try { await upload(); btn.textContent = 'Processing...'; $('processing-pill').textContent = '● In Progress'; $('processing-text').textContent = 'Your ' + $('vendor-select').selectedOptions[0].textContent + ' pipeline is running. Please wait...'; const response = await fetch('/run', { method: 'POST' }); const data = await response.json(); if (!response.ok) throw new Error(data.message || 'Pipeline failed'); $('processing-text').textContent = data.output_filename || 'Pipeline completed.'; $('processing-pill').textContent = '● Completed'; $('processing-pill').className = 'pill success'; $('completed-text').textContent = data.message; $('completed-pill').textContent = '✓ Completed'; $('completed-pill').className = 'pill success'; $('download-btn').classList.add('enabled'); showMessage(data.message + ' Report: ' + data.output_filename, 'success') } catch (err) { $('processing-pill').textContent = '● Failed'; $('processing-pill').className = 'pill error'; $('processing-text').textContent = 'Pipeline could not be completed.'; $('completed-text').textContent = err.message; $('completed-pill').textContent = '● Failed'; $('completed-pill').className = 'pill error'; showMessage(err.message, 'error') } finally { $('spinner').style.display = 'none'; btn.textContent = '▶  Run Pipeline'; btn.disabled = !(files.sap && files.vendor) } });
