from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from fastapi.responses import JSONResponse
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json

# WinRM imports
try:
    import winrm
    from winrm.protocol import Protocol
    WINRM_AVAILABLE = True
except ImportError:
    WINRM_AVAILABLE = False
    print("Warning: pywinrm not available. Install with: pip install pywinrm")

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="Active Directory Management System", version="1.0.0")
api_router = APIRouter(prefix="/api")

# Thread pool for blocking WinRM operations
executor = ThreadPoolExecutor(max_workers=4)

# Models
class WindowsServer(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    hostname: str
    username: str
    password: str
    port: int = 5985
    use_https: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_connected: Optional[datetime] = None
    status: str = "disconnected"

class WindowsServerCreate(BaseModel):
    name: str
    hostname: str
    username: str
    password: str
    port: int = 5985
    use_https: bool = False

class BackupJob(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    server_id: str
    name: str
    backup_type: str  # "system_state", "ad_objects", "full"
    schedule: str  # cron-like format
    destination_path: str
    status: str = "scheduled"  # "scheduled", "running", "completed", "failed"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None

class BackupJobCreate(BaseModel):
    server_id: str
    name: str
    backup_type: str
    schedule: str
    destination_path: str

class BackupHistory(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str
    server_id: str
    status: str
    start_time: datetime
    end_time: Optional[datetime] = None
    output: str = ""
    error_message: Optional[str] = None

class PowerShellCommand(BaseModel):
    server_id: str
    command: str
    timeout: int = 300

class ADUser(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    server_id: str
    username: str
    display_name: str
    email: str
    enabled: bool
    last_logon: Optional[datetime] = None
    created: Optional[datetime] = None

# WinRM Connection Helper
class WinRMManager:
    @staticmethod
    def create_session(server: WindowsServer):
        if not WINRM_AVAILABLE:
            raise HTTPException(status_code=500, detail="WinRM not available")
        
        protocol = 'https' if server.use_https else 'http'
        endpoint = f"{protocol}://{server.hostname}:{server.port}/wsman"
        
        session = winrm.Session(
            endpoint,
            auth=(server.username, server.password),
            transport='ntlm',
            server_cert_validation='ignore' if server.use_https else 'validate'
        )
        return session
    
    @staticmethod
    def execute_command(session, command: str, timeout: int = 300):
        try:
            result = session.run_ps(command, timeout=timeout)
            return {
                'exit_code': result.status_code,
                'stdout': result.std_out.decode('utf-8') if result.std_out else '',
                'stderr': result.std_err.decode('utf-8') if result.std_err else '',
                'success': result.status_code == 0
            }
        except Exception as e:
            return {
                'exit_code': -1,
                'stdout': '',
                'stderr': str(e),
                'success': False
            }

# Routes
@api_router.get("/")
async def root():
    return {"message": "Active Directory Management System API", "winrm_available": WINRM_AVAILABLE}

# Server Management
@api_router.post("/servers", response_model=WindowsServer)
async def create_server(server_data: WindowsServerCreate):
    server_dict = server_data.dict()
    server = WindowsServer(**server_dict)
    
    # Test connection
    try:
        def test_connection():
            session = WinRMManager.create_session(server)
            result = WinRMManager.execute_command(session, "Get-Date")
            return result['success']
        
        loop = asyncio.get_event_loop()
        is_connected = await loop.run_in_executor(executor, test_connection)
        
        if is_connected:
            server.status = "connected"
            server.last_connected = datetime.utcnow()
        else:
            server.status = "connection_failed"
            
    except Exception as e:
        server.status = "connection_failed"
    
    await db.servers.insert_one(server.dict())
    return server

@api_router.get("/servers", response_model=List[WindowsServer])
async def get_servers():
    servers = await db.servers.find().to_list(1000)
    return [WindowsServer(**server) for server in servers]

@api_router.delete("/servers/{server_id}")
async def delete_server(server_id: str):
    result = await db.servers.delete_one({"id": server_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Server not found")
    return {"message": "Server deleted successfully"}

@api_router.post("/servers/{server_id}/test")
async def test_server_connection(server_id: str):
    server_doc = await db.servers.find_one({"id": server_id})
    if not server_doc:
        raise HTTPException(status_code=404, detail="Server not found")
    
    server = WindowsServer(**server_doc)
    
    try:
        def test_connection():
            session = WinRMManager.create_session(server)
            result = WinRMManager.execute_command(session, "Get-Date; Get-WindowsFeature -Name AD-Domain-Services")
            return result
        
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(executor, test_connection)
        
        # Update server status
        update_data = {
            "status": "connected" if result['success'] else "connection_failed",
            "last_connected": datetime.utcnow() if result['success'] else server.last_connected
        }
        await db.servers.update_one({"id": server_id}, {"$set": update_data})
        
        return {
            "success": result['success'],
            "output": result['stdout'],
            "error": result['stderr'],
            "timestamp": datetime.utcnow()
        }
        
    except Exception as e:
        await db.servers.update_one({"id": server_id}, {"$set": {"status": "connection_failed"}})
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "timestamp": datetime.utcnow()
        }

# PowerShell Execution
@api_router.post("/execute")
async def execute_powershell(command_data: PowerShellCommand):
    server_doc = await db.servers.find_one({"id": command_data.server_id})
    if not server_doc:
        raise HTTPException(status_code=404, detail="Server not found")
    
    server = WindowsServer(**server_doc)
    
    try:
        def execute_command():
            session = WinRMManager.create_session(server)
            return WinRMManager.execute_command(session, command_data.command, command_data.timeout)
        
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(executor, execute_command)
        
        return {
            "success": result['success'],
            "exit_code": result['exit_code'],
            "output": result['stdout'],
            "error": result['stderr'],
            "timestamp": datetime.utcnow()
        }
        
    except Exception as e:
        return {
            "success": False,
            "exit_code": -1,
            "output": "",
            "error": str(e),
            "timestamp": datetime.utcnow()
        }

# AD Operations
@api_router.get("/servers/{server_id}/ad/users")
async def get_ad_users(server_id: str):
    server_doc = await db.servers.find_one({"id": server_id})
    if not server_doc:
        raise HTTPException(status_code=404, detail="Server not found")
    
    server = WindowsServer(**server_doc)
    
    powershell_command = """
    Import-Module ActiveDirectory
    Get-ADUser -Filter * -Properties DisplayName, EmailAddress, Enabled, LastLogonDate, Created | 
    ConvertTo-Json -Depth 2
    """
    
    try:
        def get_users():
            session = WinRMManager.create_session(server)
            return WinRMManager.execute_command(session, powershell_command)
        
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(executor, get_users)
        
        if result['success'] and result['stdout']:
            try:
                users_data = json.loads(result['stdout'])
                if not isinstance(users_data, list):
                    users_data = [users_data]
                
                users = []
                for user in users_data:
                    users.append({
                        "username": user.get("SamAccountName", ""),
                        "display_name": user.get("DisplayName", ""),
                        "email": user.get("EmailAddress", ""),
                        "enabled": user.get("Enabled", False),
                        "last_logon": user.get("LastLogonDate"),
                        "created": user.get("Created")
                    })
                
                return {"success": True, "users": users}
            except json.JSONDecodeError:
                return {"success": False, "error": "Failed to parse user data", "output": result['stdout']}
        else:
            return {"success": False, "error": result['stderr'], "output": result['stdout']}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

@api_router.get("/servers/{server_id}/ad/groups")
async def get_ad_groups(server_id: str):
    server_doc = await db.servers.find_one({"id": server_id})
    if not server_doc:
        raise HTTPException(status_code=404, detail="Server not found")
    
    server = WindowsServer(**server_doc)
    
    powershell_command = """
    Import-Module ActiveDirectory
    Get-ADGroup -Filter * -Properties Description, GroupCategory, GroupScope, Members | 
    Select-Object Name, Description, GroupCategory, GroupScope, @{Name="MemberCount";Expression={$_.Members.Count}} |
    ConvertTo-Json -Depth 2
    """
    
    try:
        def get_groups():
            session = WinRMManager.create_session(server)
            return WinRMManager.execute_command(session, powershell_command)
        
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(executor, get_groups)
        
        if result['success'] and result['stdout']:
            try:
                groups_data = json.loads(result['stdout'])
                if not isinstance(groups_data, list):
                    groups_data = [groups_data]
                
                return {"success": True, "groups": groups_data}
            except json.JSONDecodeError:
                return {"success": False, "error": "Failed to parse groups data", "output": result['stdout']}
        else:
            return {"success": False, "error": result['stderr'], "output": result['stdout']}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

# Models for Restore Operations
class RestoreJob(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    server_id: str
    name: str
    restore_type: str  # "system_state", "ad_objects", "full"
    backup_source: str  # path to backup or backup date
    status: str = "scheduled"  # "scheduled", "running", "completed", "failed"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class RestoreJobCreate(BaseModel):
    server_id: str
    name: str
    restore_type: str
    backup_source: str

class RestoreHistory(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str
    server_id: str
    restore_type: str
    backup_source: str
    status: str
    start_time: datetime
    end_time: Optional[datetime] = None
    output: str = ""
    error_message: Optional[str] = None

# Backup Management
@api_router.post("/backup-jobs", response_model=BackupJob)
async def create_backup_job(job_data: BackupJobCreate):
    job_dict = job_data.dict()
    job = BackupJob(**job_dict)
    await db.backup_jobs.insert_one(job.dict())
    return job

@api_router.get("/backup-jobs", response_model=List[BackupJob])
async def get_backup_jobs():
    jobs = await db.backup_jobs.find().to_list(1000)
    return [BackupJob(**job) for job in jobs]

@api_router.post("/backup-jobs/{job_id}/run")
async def run_backup_job(job_id: str):
    job_doc = await db.backup_jobs.find_one({"id": job_id})
    if not job_doc:
        raise HTTPException(status_code=404, detail="Backup job not found")
    
    job = BackupJob(**job_doc)
    server_doc = await db.servers.find_one({"id": job.server_id})
    if not server_doc:
        raise HTTPException(status_code=404, detail="Server not found")
    
    server = WindowsServer(**server_doc)
    
    # Create backup history entry
    history = BackupHistory(
        job_id=job_id,
        server_id=job.server_id,
        status="running",
        start_time=datetime.utcnow()
    )
    
    try:
        def run_backup():
            session = WinRMManager.create_session(server)
            
            if job.backup_type == "system_state":
                command = f"""
                $backupPath = "{job.destination_path}"
                if (!(Test-Path $backupPath)) {{ New-Item -Path $backupPath -ItemType Directory -Force }}
                wbadmin start systemstatebackup -backupTarget:$backupPath -quiet
                """
            elif job.backup_type == "ad_objects":
                command = f"""
                $backupPath = "{job.destination_path}"
                if (!(Test-Path $backupPath)) {{ New-Item -Path $backupPath -ItemType Directory -Force }}
                Import-Module ActiveDirectory
                
                # Export Users
                Get-ADUser -Filter * -Properties * | Export-Csv "$backupPath\\ADUsers_$(Get-Date -Format 'yyyyMMdd_HHmmss').csv" -NoTypeInformation
                
                # Export Groups
                Get-ADGroup -Filter * -Properties * | Export-Csv "$backupPath\\ADGroups_$(Get-Date -Format 'yyyyMMdd_HHmmss').csv" -NoTypeInformation
                
                # Export OUs
                Get-ADOrganizationalUnit -Filter * -Properties * | Export-Csv "$backupPath\\ADOUs_$(Get-Date -Format 'yyyyMMdd_HHmmss').csv" -NoTypeInformation
                
                Write-Output "AD Objects backup completed successfully"
                """
            else:  # full backup
                command = f"""
                $backupPath = "{job.destination_path}"
                if (!(Test-Path $backupPath)) {{ New-Item -Path $backupPath -ItemType Directory -Force }}
                
                # System State Backup
                wbadmin start systemstatebackup -backupTarget:$backupPath -quiet
                
                # AD Objects Export
                Import-Module ActiveDirectory
                Get-ADUser -Filter * -Properties * | Export-Csv "$backupPath\\ADUsers_$(Get-Date -Format 'yyyyMMdd_HHmmss').csv" -NoTypeInformation
                Get-ADGroup -Filter * -Properties * | Export-Csv "$backupPath\\ADGroups_$(Get-Date -Format 'yyyyMMdd_HHmmss').csv" -NoTypeInformation
                Get-ADOrganizationalUnit -Filter * -Properties * | Export-Csv "$backupPath\\ADOUs_$(Get-Date -Format 'yyyyMMdd_HHmmss').csv" -NoTypeInformation
                
                Write-Output "Full backup completed successfully"
                """
            
            return WinRMManager.execute_command(session, command, timeout=1800)  # 30 minutes timeout
        
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(executor, run_backup)
        
        # Update history
        history.end_time = datetime.utcnow()
        history.status = "completed" if result['success'] else "failed"
        history.output = result['stdout']
        if not result['success']:
            history.error_message = result['stderr']
        
        # Update job
        await db.backup_jobs.update_one(
            {"id": job_id}, 
            {"$set": {"last_run": datetime.utcnow(), "status": history.status}}
        )
        
        # Save history
        await db.backup_history.insert_one(history.dict())
        
        return {
            "success": result['success'],
            "output": result['stdout'],
            "error": result['stderr'],
            "history_id": history.id
        }
        
    except Exception as e:
        history.end_time = datetime.utcnow()
        history.status = "failed"
        history.error_message = str(e)
        await db.backup_history.insert_one(history.dict())
        
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "history_id": history.id
        }

@api_router.get("/backup-history", response_model=List[BackupHistory])
async def get_backup_history():
    history = await db.backup_history.find().sort("start_time", -1).to_list(100)
    return [BackupHistory(**h) for h in history]

# Restore Management
@api_router.post("/restore-jobs", response_model=RestoreJob)
async def create_restore_job(job_data: RestoreJobCreate):
    job_dict = job_data.dict()
    job = RestoreJob(**job_dict)
    await db.restore_jobs.insert_one(job.dict())
    return job

@api_router.get("/restore-jobs", response_model=List[RestoreJob])
async def get_restore_jobs():
    jobs = await db.restore_jobs.find().to_list(1000)
    return [RestoreJob(**job) for job in jobs]

@api_router.post("/restore-jobs/{job_id}/run")
async def run_restore_job(job_id: str):
    job_doc = await db.restore_jobs.find_one({"id": job_id})
    if not job_doc:
        raise HTTPException(status_code=404, detail="Restore job not found")
    
    job = RestoreJob(**job_doc)
    server_doc = await db.servers.find_one({"id": job.server_id})
    if not server_doc:
        raise HTTPException(status_code=404, detail="Server not found")
    
    server = WindowsServer(**server_doc)
    
    # Create restore history entry
    history = RestoreHistory(
        job_id=job_id,
        server_id=job.server_id,
        restore_type=job.restore_type,
        backup_source=job.backup_source,
        status="running",
        start_time=datetime.utcnow()
    )
    
    try:
        def run_restore():
            session = WinRMManager.create_session(server)
            
            if job.restore_type == "system_state":
                command = f"""
                $backupPath = "{job.backup_source}"
                if (!(Test-Path $backupPath)) {{
                    Write-Error "Backup path not found: $backupPath"
                    exit 1
                }}
                
                # Get the latest backup version from the path
                $backupVersions = wbadmin get versions -backupTarget:$backupPath
                if ($backupVersions -eq $null) {{
                    Write-Error "No backup versions found in $backupPath"
                    exit 1
                }}
                
                # Extract the latest version identifier (this is simplified - in real scenario you'd parse the output)
                Write-Output "Starting System State restore from $backupPath"
                wbadmin start systemstaterecovery -backupTarget:$backupPath -quiet
                Write-Output "System State restore completed"
                """
                
            elif job.restore_type == "ad_objects":
                command = f"""
                $backupPath = "{job.backup_source}"
                if (!(Test-Path $backupPath)) {{
                    Write-Error "Backup path not found: $backupPath"
                    exit 1
                }}
                
                Import-Module ActiveDirectory
                
                # Find CSV files in backup path
                $usersCsv = Get-ChildItem -Path $backupPath -Name "ADUsers_*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
                $groupsCsv = Get-ChildItem -Path $backupPath -Name "ADGroups_*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
                $ousCsv = Get-ChildItem -Path $backupPath -Name "ADOUs_*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
                
                $restoreResults = @()
                
                # Restore Organizational Units first (they need to exist before users/groups)
                if ($ousCsv) {{
                    Write-Output "Restoring Organizational Units from $ousCsv"
                    $ous = Import-Csv "$backupPath\\$ousCsv"
                    foreach ($ou in $ous) {{
                        try {{
                            $existingOU = Get-ADOrganizationalUnit -Filter "Name -eq '$($ou.Name)'" -ErrorAction SilentlyContinue
                            if (-not $existingOU) {{
                                New-ADOrganizationalUnit -Name $ou.Name -Path $ou.DistinguishedName.Substring($ou.DistinguishedName.IndexOf(',') + 1) -ErrorAction Stop
                                $restoreResults += "OU Created: $($ou.Name)"
                            }} else {{
                                $restoreResults += "OU Exists: $($ou.Name)"
                            }}
                        }} catch {{
                            $restoreResults += "OU Failed: $($ou.Name) - $($_.Exception.Message)"
                        }}
                    }}
                }}
                
                # Restore Groups
                if ($groupsCsv) {{
                    Write-Output "Restoring Groups from $groupsCsv"
                    $groups = Import-Csv "$backupPath\\$groupsCsv"
                    foreach ($group in $groups) {{
                        try {{
                            $existingGroup = Get-ADGroup -Filter "Name -eq '$($group.Name)'" -ErrorAction SilentlyContinue
                            if (-not $existingGroup) {{
                                New-ADGroup -Name $group.Name -GroupScope $group.GroupScope -GroupCategory $group.GroupCategory -ErrorAction Stop
                                $restoreResults += "Group Created: $($group.Name)"
                            }} else {{
                                $restoreResults += "Group Exists: $($group.Name)"
                            }}
                        }} catch {{
                            $restoreResults += "Group Failed: $($group.Name) - $($_.Exception.Message)"
                        }}
                    }}
                }}
                
                # Restore Users
                if ($usersCsv) {{
                    Write-Output "Restoring Users from $usersCsv"
                    $users = Import-Csv "$backupPath\\$usersCsv"
                    foreach ($user in $users) {{
                        try {{
                            $existingUser = Get-ADUser -Filter "SamAccountName -eq '$($user.SamAccountName)'" -ErrorAction SilentlyContinue
                            if (-not $existingUser) {{
                                $securePassword = ConvertTo-SecureString "TempPassword123!" -AsPlainText -Force
                                New-ADUser -SamAccountName $user.SamAccountName -Name $user.Name -DisplayName $user.DisplayName -EmailAddress $user.EmailAddress -AccountPassword $securePassword -Enabled $([bool]::Parse($user.Enabled)) -ErrorAction Stop
                                $restoreResults += "User Created: $($user.SamAccountName)"
                            }} else {{
                                $restoreResults += "User Exists: $($user.SamAccountName)"
                            }}
                        }} catch {{
                            $restoreResults += "User Failed: $($user.SamAccountName) - $($_.Exception.Message)"
                        }}
                    }}
                }}
                
                Write-Output "AD Objects restore completed"
                Write-Output "Restore Results:"
                $restoreResults | ForEach-Object {{ Write-Output $_ }}
                """
                
            else:  # full restore
                command = f"""
                $backupPath = "{job.backup_source}"
                if (!(Test-Path $backupPath)) {{
                    Write-Error "Backup path not found: $backupPath"
                    exit 1
                }}
                
                Write-Output "Starting Full Restore from $backupPath"
                
                # First restore System State
                Write-Output "Step 1: Restoring System State"
                $backupVersions = wbadmin get versions -backupTarget:$backupPath
                if ($backupVersions -ne $null) {{
                    wbadmin start systemstaterecovery -backupTarget:$backupPath -quiet
                    Write-Output "System State restore completed"
                }} else {{
                    Write-Warning "No system state backup found, skipping system state restore"
                }}
                
                # Then restore AD Objects
                Write-Output "Step 2: Restoring AD Objects"
                Import-Module ActiveDirectory
                
                # Find CSV files in backup path
                $usersCsv = Get-ChildItem -Path $backupPath -Name "ADUsers_*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
                $groupsCsv = Get-ChildItem -Path $backupPath -Name "ADGroups_*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
                
                $restoreResults = @()
                
                # Restore Groups first
                if ($groupsCsv) {{
                    $groups = Import-Csv "$backupPath\\$groupsCsv"
                    foreach ($group in $groups) {{
                        try {{
                            $existingGroup = Get-ADGroup -Filter "Name -eq '$($group.Name)'" -ErrorAction SilentlyContinue
                            if (-not $existingGroup) {{
                                New-ADGroup -Name $group.Name -GroupScope $group.GroupScope -GroupCategory $group.GroupCategory -ErrorAction Stop
                                $restoreResults += "Group Created: $($group.Name)"
                            }}
                        }} catch {{
                            $restoreResults += "Group Failed: $($group.Name) - $($_.Exception.Message)"
                        }}
                    }}
                }}
                
                # Then restore Users
                if ($usersCsv) {{
                    $users = Import-Csv "$backupPath\\$usersCsv"
                    foreach ($user in $users) {{
                        try {{
                            $existingUser = Get-ADUser -Filter "SamAccountName -eq '$($user.SamAccountName)'" -ErrorAction SilentlyContinue
                            if (-not $existingUser) {{
                                $securePassword = ConvertTo-SecureString "TempPassword123!" -AsPlainText -Force
                                New-ADUser -SamAccountName $user.SamAccountName -Name $user.Name -DisplayName $user.DisplayName -EmailAddress $user.EmailAddress -AccountPassword $securePassword -Enabled $([bool]::Parse($user.Enabled)) -ErrorAction Stop
                                $restoreResults += "User Created: $($user.SamAccountName)"
                            }}
                        }} catch {{
                            $restoreResults += "User Failed: $($user.SamAccountName) - $($_.Exception.Message)"
                        }}
                    }}
                }}
                
                Write-Output "Full restore completed successfully"
                $restoreResults | ForEach-Object {{ Write-Output $_ }}
                """
            
            return WinRMManager.execute_command(session, command, timeout=3600)  # 60 minutes timeout for restore
        
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(executor, run_restore)
        
        # Update history
        history.end_time = datetime.utcnow()
        history.status = "completed" if result['success'] else "failed"
        history.output = result['stdout']
        if not result['success']:
            history.error_message = result['stderr']
        
        # Update job
        await db.restore_jobs.update_one(
            {"id": job_id}, 
            {"$set": {"started_at": history.start_time, "completed_at": history.end_time, "status": history.status}}
        )
        
        # Save history
        await db.restore_history.insert_one(history.dict())
        
        return {
            "success": result['success'],
            "output": result['stdout'],
            "error": result['stderr'],
            "history_id": history.id
        }
        
    except Exception as e:
        history.end_time = datetime.utcnow()
        history.status = "failed"
        history.error_message = str(e)
        await db.restore_history.insert_one(history.dict())
        
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "history_id": history.id
        }

@api_router.get("/restore-history", response_model=List[RestoreHistory])
async def get_restore_history():
    history = await db.restore_history.find().sort("start_time", -1).to_list(100)
    return [RestoreHistory(**h) for h in history]

@api_router.get("/servers/{server_id}/backup-versions")
async def get_backup_versions(server_id: str):
    """Get available backup versions/dates for a server"""
    server_doc = await db.servers.find_one({"id": server_id})
    if not server_doc:
        raise HTTPException(status_code=404, detail="Server not found")
    
    # Get backup jobs for this server to find backup paths
    backup_jobs = await db.backup_jobs.find({"server_id": server_id}).to_list(100)
    backup_history = await db.backup_history.find({"server_id": server_id, "status": "completed"}).sort("start_time", -1).to_list(100)
    
    backup_versions = []
    
    # Add backup history entries as available restore points
    for history in backup_history:
        job = next((j for j in backup_jobs if j["id"] == history["job_id"]), None)
        if job:
            backup_versions.append({
                "id": history["id"],
                "date": history["start_time"],
                "type": job["backup_type"],
                "path": job["destination_path"],
                "status": history["status"],
                "job_name": job["name"]
            })
    
    return {"success": True, "versions": backup_versions}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()