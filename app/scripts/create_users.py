import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models.database import User, Tenant, System, Policy, Base
from app.core.database import engine
import uuid


def init_database():
    """Initialize database - HONEST version"""
    db = SessionLocal()
    
    try:
        print("🚀 Initializing GatePath PASGP Database...")
        
        # Create tables
        print("📋 Creating database tables...")
        Base.metadata.create_all(bind=engine)
        print("✅ Tables created")
        
        # Create tenant
        tenant_id = uuid.UUID('00000000-0000-0000-0000-000000000001')
        tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
        
        if not tenant:
            tenant = Tenant(
                id=tenant_id,
                name='PropertyPro Realty',
                idp_config={
                    'issuer': 'http://localhost:8080',
                    'client_id': 'gatepath-web'
                },
                is_active=True
            )
            db.add(tenant)
            db.commit()
            db.refresh(tenant)
            print(f"✅ CREATED TENANT → {tenant.name} | {tenant.id}")
        else:
            print(f"ℹ️  Tenant already exists → {tenant.name}")
        
        # CREATE USERS (THE PART THAT WAS MISSING)
        users_data = [
            {
                'email': 'admin@propertypro.com',
                'name': 'System Administrator',
                'role': 'admin',
                'department': 'IT'
            },
            {
                'email': 'joe.martinez@propertypro.com',
                'name': 'Joe Martinez',
                'role': 'admin',
                'department': 'IT'
            },
            {
                'email': 'ann.chen@propertypro.com',
                'name': 'Ann Chen',
                'role': 'manager',
                'department': 'Sales'
            },
            {
                'email': 'carol.williams@propertypro.com',
                'name': 'Carol Williams',
                'role': 'user',
                'department': 'Sales'
            }
        ]
        
        print("\n📧 Creating users...")
        for user_data in users_data:
            existing = db.query(User).filter(User.email == user_data['email']).first()
            
            if not existing:
                user = User(
                    tenant_id=tenant_id,
                    email=user_data['email'],
                    name=user_data['name'],
                    role=user_data['role'],
                    department=user_data['department'],
                    idp_user_id=user_data['email'].split('@')[0],
                    is_active=True
                )
                db.add(user)
                db.commit()
                db.refresh(user)
                print(f"✅ INSERTED USER → {user.email} | {user.id} | Role: {user.role}")
            else:
                print(f"ℹ️  User exists → {existing.email}")
        
        # Create systems (without vault - it's not initialized)
        systems_data = [
            {
                'name': 'Land Registry Database',
                'system_type': 'web',
                'sensitivity_level': 'critical',
                'owner_email': 'admin@propertypro.com'
            },
            {
                'name': 'Client CRM System',
                'system_type': 'web',
                'sensitivity_level': 'high',
                'owner_email': 'admin@propertypro.com'
            },
            {
                'name': 'Financial Transactions',
                'system_type': 'web',
                'sensitivity_level': 'critical',
                'owner_email': 'admin@propertypro.com'
            }
        ]
        
        print("\n🖥️  Creating systems...")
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
                    connection_config={'url': 'https://example.com'},
                    vault_credential_path=f"systems/{sys_data['name'].lower().replace(' ', '-')}",
                    owner_email=sys_data['owner_email'],
                    is_active=True
                )
                db.add(system)
                db.commit()
                print(f"✅ INSERTED SYSTEM → {system.name}")
            else:
                print(f"ℹ️  System exists → {existing.name}")
        
        # Final count
        user_count = db.query(User).count()
        system_count = db.query(System).count()
        
        print("\n" + "="*70)
        print("🎉 Database Initialization Complete!")
        print("="*70)
        print(f"👥 Users in database: {user_count}")
        print(f"🖥️  Systems in database: {system_count}")
        print("="*70)
        print("\n📧 Login with any of these emails:")
        
        users = db.query(User).all()
        for u in users:
            print(f"   • {u.email} ({u.role})")
        
        print("\n🔐 Authentication: Email-based (no password required)")
        print("="*70)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == '__main__':
    init_database()