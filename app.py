from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from database import RentDatabase
import os

app = Flask(__name__, static_folder='static')
CORS(app)

db = RentDatabase()

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/tenants', methods=['GET'])
def get_tenants():
    """Get all tenants"""
    tenants = db.get_all_tenants()
    return jsonify(tenants)

@app.route('/api/months', methods=['GET'])
def get_months():
    """Get all months"""
    months = [
        "January 2026", "February 2026", "March 2026", "April 2026",
        "May 2026", "June 2026", "July 2026", "August 2026",
        "September 2026", "October 2026", "November 2026", "December 2026"
    ]
    return jsonify(months)

@app.route('/api/payment', methods=['POST'])
def add_payment():
    """Add a payment"""
    data = request.json
    result = db.add_payment(
        data['tenantName'],
        data['month'],
        float(data['amountPaid']),
        data['dateReceived']
    )
    return jsonify(result)

@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    """Get dashboard summary"""
    summary = db.get_dashboard_data()
    return jsonify(summary)

@app.route('/api/tenant-payment/<tenant_name>/<month>', methods=['GET'])
def get_tenant_payment(tenant_name, month):
    """Get payment details for a tenant in a month"""
    payment = db.get_tenant_payment(tenant_name, month)
    if payment:
        return jsonify(payment)
    return jsonify({'error': 'Not found'}), 404

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 RENT TRACKER SERVER STARTING")
    print("="*60)
    print("\n📱 Open your browser and go to:")
    print("   http://localhost:5000")
    print("\n💡 Press Ctrl+C to stop the server\n")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
