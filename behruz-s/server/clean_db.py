import os
import shutil

# Database path
db_path = os.path.join(os.path.dirname(__file__), 'database', 'c2.db')

if os.path.exists(db_path):
    print(f"Connecting to database at {db_path}...")
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from models import Agent, Command, Log, FileTransfer, Base

    engine = create_engine(f'sqlite:///{db_path}')
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        # Delete data from all tables except User
        num_commands = session.query(Command).delete()
        num_transfers = session.query(FileTransfer).delete()
        num_logs = session.query(Log).delete()
        num_agents = session.query(Agent).delete()
        
        session.commit()
        
        print(f"Database Reset Complete:")
        print(f"- {num_agents} Agents deleted")
        print(f"- {num_commands} Commands deleted")
        print(f"- {num_logs} Logs deleted")
        print(f"- {num_transfers} File Transfers deleted")
    except Exception as e:
        session.rollback()
        print(f"Error clearing database: {e}")
    finally:
        session.close()

# Clear uploads directory
uploads_dir = os.path.join(os.path.dirname(__file__), 'uploads')
if os.path.exists(uploads_dir):
    print(f"Clearing uploads directory: {uploads_dir}...")
    for filename in os.listdir(uploads_dir):
        file_path = os.path.join(uploads_dir, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as e:
            print(f'Failed to delete {file_path}. Reason: {e}')
    print("Uploads directory cleared.")
    
# Clear templates temp binaries if any
tmp_dir = '/tmp'
for filename in os.listdir(tmp_dir):
    if filename.startswith('agent_') and filename.endswith('.py'):
        file_path = os.path.join(tmp_dir, filename)
        try:
            os.unlink(file_path)
        except:
            pass
            
print("Cleanup finished successfully! The dashboard is now clean.")
