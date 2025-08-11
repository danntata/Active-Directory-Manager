# Active Directory Web Manager - Setup Guide

## Overview

This web-based Active Directory management solution provides remote backup scheduling, PowerShell execution coordination, backup status monitoring, and user-friendly AD operations through WinRM/PowerShell remoting.

## 🚀 Quick Start

### Prerequisites

1. **Windows Server 2022** with Active Directory Domain Services installed
2. **WinRM enabled and configured** on the Windows Server
3. **Administrator privileges** on the Windows Server
4. **Network connectivity** between the web application and Windows Server

### Step 1: Configure WinRM on Windows Server 2022

Open PowerShell as Administrator on your Windows Server and run these commands:

```powershell
# Enable WinRM service
Enable-PSRemoting -Force

# Configure WinRM for remote management
winrm quickconfig -force

# Set authentication methods
Set-Item WSMan:\localhost\Service\Auth\Basic $true
Set-Item WSMan:\localhost\Service\Auth\Kerberos $true
Set-Item WSMan:\localhost\Service\Auth\NTLM $true

# Configure trusted hosts (replace with your web app server IP)
Set-Item WSMan:\localhost\Client\TrustedHosts -Value "*" -Force

# Set maximum memory per shell (optional, for large operations)
Set-Item WSMan:\localhost\Shell\MaxMemoryPerShellMB 1024

# Configure firewall rules
New-NetFirewallRule -DisplayName "WinRM HTTP" -Direction Inbound -Protocol TCP -LocalPort 5985 -Action Allow
New-NetFirewallRule -DisplayName "WinRM HTTPS" -Direction Inbound -Protocol TCP -LocalPort 5986 -Action Allow

# Test WinRM configuration
Test-WSMan localhost

# Restart WinRM service
Restart-Service WinRM
```

### Step 2: Configure HTTPS (Recommended for Production)

For secure connections, configure HTTPS:

```powershell
# Create self-signed certificate (or use your CA certificate)
$cert = New-SelfSignedCertificate -DnsName "YourServerName" -CertStoreLocation "cert:\LocalMachine\My"

# Configure HTTPS listener
New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * -CertificateThumbprint $cert.Thumbprint -Force

# Verify listeners
Get-ChildItem WSMan:\localhost\Listener
```

### Step 3: Create Service Account (Recommended)

Create a dedicated service account for AD operations:

```powershell
# Create service account
New-ADUser -Name "ADWebManager" -AccountPassword (ConvertTo-SecureString "SecurePassword123!" -AsPlainText -Force) -Enabled $true

# Add to necessary groups
Add-ADGroupMember -Identity "Domain Admins" -Members "ADWebManager"
Add-ADGroupMember -Identity "Backup Operators" -Members "ADWebManager"

# Set password to never expire (optional)
Set-ADUser -Identity "ADWebManager" -PasswordNeverExpires $true
```

### Step 4: Test WinRM Connection

Test the connection from your web server (or any machine):

```powershell
# Test basic connectivity
Test-NetConnection -ComputerName "YourServerIP" -Port 5985

# Test WinRM specifically
Test-WSMan -ComputerName "YourServerIP" -Credential (Get-Credential)
```

## 🔧 Application Features

### 1. Server Management
- **Add Windows Servers**: Connect to multiple Windows Server 2022 instances
- **Connection Testing**: Verify WinRM connectivity and AD availability
- **Status Monitoring**: Real-time server status tracking

### 2. Backup Management
- **Scheduled Backups**: Create automated backup jobs with cron scheduling
- **Multiple Backup Types**:
  - **System State**: Complete system state backup using `wbadmin`
  - **AD Objects**: Export AD users, groups, and OUs to CSV
  - **Full Backup**: Combined system state and AD objects
- **Manual Execution**: Run backup jobs on-demand

### 3. Restore Management
- **Restore Jobs**: Create restore operations from existing backups
- **Multiple Restore Types**:
  - **System State Restore**: Restore complete system state using `wbadmin`
  - **AD Objects Restore**: Import AD users, groups, and OUs from CSV files
  - **Full Restore**: Combined system state and AD objects restoration
- **Backup Version Selection**: Choose from available backup versions
- **Restore History**: Track all restore operations with detailed logs

### 4. Active Directory Operations
- **User Management**: View and manage AD users
- **Group Management**: View and manage AD groups
- **Real-time Data**: Fetch current AD information via PowerShell

### 5. Remote PowerShell Execution
- **Custom Commands**: Execute any PowerShell command remotely
- **Timeout Control**: Configure execution timeouts
- **Output Capture**: View command results and errors

### 6. Monitoring & History
- **Backup History**: Track all backup operations with timestamps
- **Restore History**: Monitor all restore operations and their outcomes
- **Status Tracking**: Monitor job success/failure rates
- **Detailed Logs**: View detailed output from backup and restore operations

## 📱 Using the Web Interface

### Adding a Server

1. Navigate to the **Servers** tab
2. Fill in the server details:
   - **Server Name**: Friendly name for identification
   - **Hostname/IP**: Windows Server IP address or hostname
   - **Username**: Domain administrator username (e.g., `DOMAIN\ADWebManager`)
   - **Password**: Service account password
   - **WinRM Port**: Default is 5985 (HTTP) or 5986 (HTTPS)
   - **Use HTTPS**: Toggle for secure connections
3. Click **Add Server**
4. Test the connection using the refresh button

### Creating Backup Jobs

1. Navigate to the **Backups** tab
2. Select a connected server
3. Configure the backup job:
   - **Job Name**: Descriptive name
   - **Backup Type**: Choose from System State, AD Objects, or Full
   - **Destination Path**: Windows path for backups (e.g., `C:\ADBackups`)
   - **Schedule**: Cron format (e.g., `0 2 * * *` for daily at 2 AM)
4. Click **Create Job**
5. Run immediately or wait for scheduled execution

### Creating Restore Jobs

1. Navigate to the **Restore** tab
2. Select a connected server
3. Configure the restore job:
   - **Job Name**: Descriptive name for the restore operation
   - **Restore Type**: Choose from System State, AD Objects, or Full
   - **Backup Source Path**: Path to the backup folder (e.g., `C:\ADBackups\2025-01-11_120000`)
4. Review available backup versions for the selected server
5. Click **Create Restore Job**
6. Run the restore job when ready (confirmation dialog will appear)

### Executing PowerShell Commands

1. Navigate to the **PowerShell** tab
2. Select a connected server
3. Enter your PowerShell command
4. Set timeout (default: 300 seconds)
5. Click **Execute**
6. View output in the results area

### Monitoring Operations

1. Navigate to the **Monitoring** tab
2. Switch between **Backup History** and **Restore History** tabs
3. View operation status and timestamps
4. Click **View Output** or **View Details** to see detailed logs

## 🔒 Security Considerations

### Network Security
- Use HTTPS for WinRM connections in production
- Implement network segmentation between web app and domain controllers
- Configure firewall rules to restrict WinRM access

### Authentication
- Use dedicated service accounts with minimal required privileges
- Rotate passwords regularly
- Consider using certificates for authentication

### Backup Security
- Encrypt backup destinations
- Implement access controls on backup folders
- Monitor backup file integrity

## 🛠️ Troubleshooting

### Common Issues

**1. Connection Failed - "Access is denied"**
```
Solution: Verify credentials and ensure the account has WinRM permissions
Check: User Account Control (UAC) settings on Windows Server
```

**2. WinRM Service Unavailable**
```
Solution: Restart WinRM service on Windows Server
Command: Restart-Service WinRM
```

**3. Firewall Blocking Connection**
```
Solution: Verify firewall rules allow WinRM ports (5985/5986)
Check: Windows Defender Firewall settings
```

**4. PowerShell Execution Policy**
```
Solution: Set execution policy on Windows Server
Command: Set-ExecutionPolicy RemoteSigned -Force
```

**5. Backup Destination Access Denied**
```
Solution: Ensure service account has write permissions to backup path
Check: NTFS permissions on destination folder
```

### Diagnostic Commands

Test WinRM from web server:
```bash
# Test network connectivity
nc -zv [SERVER_IP] 5985

# Test from Python (if pywinrm installed locally)
python3 -c "
import winrm
session = winrm.Session('http://[SERVER_IP]:5985/wsman', auth=('[USERNAME]', '[PASSWORD]'))
result = session.run_ps('Get-Date')
print(result.std_out.decode())
"
```

Check WinRM configuration on Windows Server:
```powershell
# View WinRM configuration
winrm get winrm/config

# Check listeners
winrm enumerate winrm/config/listener

# Test local WinRM
Test-WSMan localhost
```

## 📋 Backup & Restore Types Explained

### System State Backup
- Uses Windows `wbadmin` utility
- Backs up critical system files, registry, and AD database
- Requires Windows Server Backup feature
- Destination: Creates system state backup files

### AD Objects Backup
- Exports AD data to CSV files using PowerShell
- Includes: Users, Groups, Organizational Units
- Lightweight and fast
- Destination: Creates CSV files for each object type

### Full Backup
- Combines System State and AD Objects backups
- Most comprehensive backup option
- Takes longer but provides complete recovery options
- Destination: Creates both system state files and CSV exports

### System State Restore
- Uses Windows `wbadmin` utility for restoration
- Restores critical system files, registry, and AD database
- Requires system restart in most cases
- Source: Reads from system state backup files

### AD Objects Restore  
- Imports AD data from CSV files using PowerShell
- Restores: Users, Groups, Organizational Units
- Non-destructive - checks for existing objects before creation
- Faster than full system restore
- Source: Reads from CSV backup files

### Full Restore
- Combines System State and AD Objects restoration
- Most comprehensive restore option
- Restores both system-level and object-level data
- May require system restart
- Source: Uses both system state files and CSV exports

## ⚠️ Important Restore Considerations

### Before Running Restores
1. **Test Environment**: Always test restores in a lab environment first
2. **Domain Controller Isolation**: Consider isolating the DC during restore
3. **Backup Verification**: Verify backup integrity before restore
4. **Service Account Permissions**: Ensure restore account has necessary privileges

### System State Restore Notes
- **System Restart Required**: System state restores typically require a restart
- **Authoritative vs Non-Authoritative**: Choose appropriate restore mode
- **Domain Controller Considerations**: Be aware of USN rollback issues
- **SYSVOL Restore**: May require additional SYSVOL synchronization

### AD Objects Restore Notes
- **Duplicate Prevention**: The system checks for existing objects before creation
- **Password Reset**: Restored users get temporary passwords (`TempPassword123!`)
- **Group Memberships**: Group memberships may need manual restoration
- **Permissions**: Object permissions may need to be reapplied

## 🔄 Scheduling Format

Backup jobs use cron-style scheduling:

```
# Format: minute hour day month weekday
# Examples:
0 2 * * *     # Daily at 2:00 AM
0 2 * * 0     # Weekly on Sunday at 2:00 AM  
0 2 1 * *     # Monthly on 1st at 2:00 AM
0 */6 * * *   # Every 6 hours
30 1 * * 1-5  # Weekdays at 1:30 AM
```

## 📞 Support

For technical support or issues:

1. Check the troubleshooting section above
2. Verify WinRM configuration on Windows Server
3. Test network connectivity between systems
4. Review application logs for detailed error messages

## 🎯 Best Practices

1. **Regular Testing**: Test restore procedures regularly
2. **Multiple Backup Types**: Use different backup types for redundancy
3. **Monitor Disk Space**: Ensure adequate space for backup destinations
4. **Secure Storage**: Store backups on separate, secured systems
5. **Documentation**: Keep records of backup schedules and procedures
6. **Network Monitoring**: Monitor network connectivity between systems
7. **Service Account Management**: Regularly review and rotate service account credentials

---

**Version**: 1.0.0  
**Last Updated**: January 2025  
**Compatible with**: Windows Server 2022, WinRM, Active Directory Domain Services