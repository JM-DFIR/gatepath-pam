import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models.database import Tenant, System, Policy
from app.core.vault_client import vault_client
import uuid


def init_database():
    """Initialize database with sample data"""
    db = SessionLocal()
    
    try:
        print("🚀 Initializing Gatepath PASGP Database...")
        
        # Create demo tenant
        tenant_id = uuid.UUID('00000000-0000-0000-0000-000000000001')
        tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
        
        if not tenant:
            tenant = Tenant(
                id=tenant_id,
                name='PropertyPro Realty',
                idp_config={
                    'issuer': 'http://mock-idp:8080',
                    'client_id': 'gatepath-web',
                    'client_secret': 'gatepath-secret'
                },
                is_active=True
            )
            db.add(tenant)
            print("✅ Created demo tenant: PropertyPro Realty")
        else:
            print("ℹ️  Demo tenant already exists")
        
        db.commit()
        
        # Create sample systems
        systems_data = [
            {
                'name': 'Land Registry Database',
                'system_type': 'web',
                'sensitivity_level': 'critical',
                'connection_config': {
                    'url': 'https://httpbin.org/basic-auth/registry/secure2024',
                    'description': 'National land registry access portal'
                },
                'vault_path': 'systems/land-registry',
                'owner_email': 'edwin.ochieng@propertypro.com'
            },
            {
                'name': 'Client CRM System',
                'system_type': 'web',
                'sensitivity_level': 'high',
                'connection_config': {
                    'url': 'https://httpbin.org/basic-auth/crm/propro2024',
                    'description': 'Customer relationship management'
                },
                'vault_path': 'systems/client-crm',
                'owner_email': 'ann.chen@propertypro.com'
            },
            {
                'name': 'Property Valuation Portal',
                'system_type': 'web',
                'sensitivity_level': 'medium',
                'connection_config': {
                    'url': 'https://httpbin.org/basic-auth/valuation/val2024',
                    'description': 'Property appraisal tools'
                },
                'vault_path': 'systems/valuation-portal',
                'owner_email': 'ann.chen@propertypro.com'
            },
            {
                'name': 'Financial Transactions System',
                'system_type': 'web',
                'sensitivity_level': 'critical',
                'connection_config': {
                    'url': 'https://httpbin.org/basic-auth/finance/fin2024',
                    'description': 'Payment processing and escrow'
                },
                'vault_path': 'systems/finance-system',
                'owner_email': 'grace.mwangi@propertypro.com'
            },
            {
                'name': 'Legal Documents Archive',
                'system_type': 'web',
                'sensitivity_level': 'high',
                'connection_config': {
                    'url': 'https://httpbin.org/basic-auth/legal/leg2024',
                    'description': 'Contracts and compliance documents'
                },
                'vault_path': 'systems/legal-archive',
                'owner_email': 'edwin.ochieng@propertypro.com'
            },
            {
                'name': 'Marketing Analytics Dashboard',
                'system_type': 'web',
                'sensitivity_level': 'low',
                'connection_config': {
                    'url': 'https://httpbin.org/basic-auth/marketing/mkt2024',
                    'description': 'Campaign performance metrics'
                },
                'vault_path': 'systems/marketing-analytics',
                'owner_email': 'ann.chen@propertypro.com'
            }
        ]
        
        for sys_data in systems_data:
            existing = db.query(System).filter(
                System.tenant_id == tenant_id,
                System.name == sys_data['name']
            ).first()
            
            if not existing:
                system = System(
                    tenant_id=tenant_id,
                    name=sys_data['name'],
                    system_type=sys_data['system_type'],
                    sensitivity_level=sys_data['sensitivity_level'],
                    connection_config=sys_data['connection_config'],
                    vault_credential_path=sys_data['vault_path'],
                    owner_email=sys_data['owner_email'],
                    is_active=True
                )
                db.add(system)
                
                # Store credentials in Vault
                vault_client.store_credential(
                    sys_data['vault_path'],
                    {'username': 'admin', 'password': 'password'}
                )
                
                print(f"✅ Created system: {sys_data['name']}")
        
        db.commit()
        
        # Create default policy
        policy = db.query(Policy).filter(
            Policy.tenant_id == tenant_id,
            Policy.name == 'PropertyPro Access Control Policy'
        ).first()
        
        if not policy:
            policy = Policy(
                tenant_id=tenant_id,
                name='PropertyPro Access Control Policy',
                version=1,
                rules=[
                    {
                        'name': 'Auto-approve sales to CRM and valuation',
                        'condition': {
                            'role': ['sales_manager', 'sales_agent'],
                            'system_sensitivity': ['low', 'medium'],
                            'time_window': {'start': '06:00', 'end': '22:00'}
                        },
                        'action': 'approve',
                        'priority': 20
                    },
                    {
                        'name': 'Escalate critical systems',
                        'condition': {
                            'system_sensitivity': ['critical']
                        },
                        'action': 'escalate',
                        'priority': 100
                    },
                    {
                        'name': 'Auto-approve admins during business hours',
                        'condition': {
                            'role': ['admin'],
                            'time_window': {'start': '07:00', 'end': '19:00'}
                        },
                        'action': 'approve',
                        'priority': 50
                    }
                ],
                is_active=True
            )
            db.add(policy)
            print("✅ Created default policy")
        
        db.commit()
        
        print("\n🎉 Database initialization complete!")
        print("\n🏢 PropertyPro Realty - Access Control System")
        print("\nSample login credentials:")
        print("  Admin (IT):")
        print("    Email: joe.martinez@propertypro.com")
        print("    Password: password")
        print("\n  Sales Manager:")
        print("    Email: ann.chen@propertypro.com")
        print("    Password: password")
        print("\n  Sales Agent:")
        print("    Email: carol.williams@propertypro.com")
        print("    Password: password")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == '__main__':
    init_database()