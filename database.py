import sqlite3
from datetime import datetime
import json

class RentDatabase:
    def __init__(self, db_file='rent_tracker.db'):
        self.db_file = db_file
        self.init_database()
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Initialize database with tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tenants table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tenants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                whatsapp TEXT NOT NULL,
                base_rent REAL DEFAULT 3500,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Payments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id INTEGER NOT NULL,
                month TEXT NOT NULL,
                amount_paid REAL NOT NULL,
                date_received DATE NOT NULL,
                payment_confirmed BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (tenant_id) REFERENCES tenants(id),
                UNIQUE(tenant_id, month)
            )
        ''')
        
        # Insert default tenants if not exists
        tenants = [
            ('Tenant 1', '+254700000001'),
            ('Tenant 2', '+254700000002'),
            ('Tenant 3', '+254700000003'),
            ('Tenant 4', '+254700000004'),
            ('Tenant 5', '+254700000005'),
            ('Tenant 6', '+254700000006')
        ]
        
        for name, whatsapp in tenants:
            cursor.execute('''
                INSERT OR IGNORE INTO tenants (name, whatsapp)
                VALUES (?, ?)
            ''', (name, whatsapp))
        
        conn.commit()
        conn.close()
    
    def get_all_tenants(self):
        """Get all tenants"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, name, whatsapp, base_rent FROM tenants ORDER BY name')
        tenants = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return tenants
    
    def get_tenant_by_name(self, name):
        """Get tenant by name"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tenants WHERE name = ?', (name,))
        tenant = cursor.fetchone()
        conn.close()
        return dict(tenant) if tenant else None
    
    def add_payment(self, tenant_name, month, amount_paid, date_received):
        """Add or update payment"""
        tenant = self.get_tenant_by_name(tenant_name)
        if not tenant:
            return {'success': False, 'message': 'Tenant not found'}
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO payments (tenant_id, month, amount_paid, date_received)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(tenant_id, month) 
                DO UPDATE SET 
                    amount_paid = excluded.amount_paid,
                    date_received = excluded.date_received,
                    payment_confirmed = 1
            ''', (tenant['id'], month, amount_paid, date_received))
            
            conn.commit()
            
            # Get balance
            balance = self.calculate_balance(tenant['id'], month)
            receipt = self.generate_receipt(tenant_name, month, tenant['base_rent'], 
                                            amount_paid, date_received, balance)
            
            conn.close()
            return {
                'success': True,
                'message': 'Payment recorded successfully!',
                'balance': balance,
                'receipt': receipt
            }
        except Exception as e:
            conn.close()
            return {'success': False, 'message': str(e)}
    
    def calculate_balance(self, tenant_id, month):
        """Calculate balance for a tenant in a specific month"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Get tenant base rent
        cursor.execute('SELECT base_rent FROM tenants WHERE id = ?', (tenant_id,))
        base_rent = cursor.fetchone()['base_rent']
        
        # Get payment for this month
        cursor.execute('''
            SELECT amount_paid FROM payments 
            WHERE tenant_id = ? AND month = ?
        ''', (tenant_id, month))
        
        payment = cursor.fetchone()
        amount_paid = payment['amount_paid'] if payment else 0
        
        conn.close()
        return base_rent - amount_paid
    
    def generate_receipt(self, tenant_name, month, rent_amount, amount_paid, 
                        date_received, balance):
        """Generate receipt text"""
        if balance == 0:
            status = "PAID IN FULL"
        elif balance < 0:
            status = f"OVERPAID - KES {abs(balance):,.0f} FORWARDED"
        else:
            status = "BALANCE DUE"
        
        date_str = datetime.strptime(date_received, '%Y-%m-%d').strftime('%d/%m/%Y')
        
        receipt = f"""RENT RECEIPT

Tenant: {tenant_name}
Month: {month}
Rent Amount: KES {rent_amount:,.0f}
Amount Paid: KES {amount_paid:,.0f}
Date Received: {date_str}
Balance: KES {balance:,.0f}
Status: {status}

Thank you for your payment!"""
        
        return receipt
    
    def get_dashboard_data(self):
        """Get summary data for all tenants"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        months_2026 = [
            "January 2026", "February 2026", "March 2026", "April 2026",
            "May 2026", "June 2026", "July 2026", "August 2026",
            "September 2026", "October 2026", "November 2026", "December 2026"
        ]
        
        summary = []
        
        cursor.execute('SELECT id, name, base_rent FROM tenants ORDER BY name')
        tenants = cursor.fetchall()
        
        for tenant in tenants:
            tenant_id = tenant['id']
            base_rent = tenant['base_rent']
            
            # Get all payments for this tenant
            cursor.execute('''
                SELECT month, amount_paid FROM payments 
                WHERE tenant_id = ?
            ''', (tenant_id,))
            
            payments = cursor.fetchall()
            payment_dict = {p['month']: p['amount_paid'] for p in payments}
            
            total_paid = sum(payment_dict.values())
            total_due = base_rent * 12
            outstanding = total_due - total_paid
            months_paid = len([m for m in months_2026 if m in payment_dict])
            payment_rate = (total_paid / total_due * 100) if total_due > 0 else 0
            
            summary.append({
                'tenant': tenant['name'],
                'totalDue': total_due,
                'totalPaid': total_paid,
                'outstanding': outstanding,
                'monthsPaid': months_paid,
                'monthsPending': 12 - months_paid,
                'paymentRate': round(payment_rate, 1)
            })
        
        conn.close()
        return summary
    
    def get_tenant_payment(self, tenant_name, month):
        """Get payment details for a tenant in a specific month"""
        tenant = self.get_tenant_by_name(tenant_name)
        if not tenant:
            return None
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT amount_paid, date_received, payment_confirmed 
            FROM payments 
            WHERE tenant_id = ? AND month = ?
        ''', (tenant['id'], month))
        
        payment = cursor.fetchone()
        conn.close()
        
        if payment:
            return {
                'amountPaid': payment['amount_paid'],
                'dateReceived': payment['date_received'],
                'paymentConfirmed': bool(payment['payment_confirmed']),
                'balance': self.calculate_balance(tenant['id'], month)
            }
        else:
            return {
                'amountPaid': 0,
                'dateReceived': None,
                'paymentConfirmed': False,
                'balance': tenant['base_rent']
            }
