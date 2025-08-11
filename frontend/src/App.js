import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Badge } from './components/ui/badge';
import { Alert, AlertDescription } from './components/ui/alert';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Textarea } from './components/ui/textarea';
import { Switch } from './components/ui/switch';
import { Separator } from './components/ui/separator';
import { ScrollArea } from './components/ui/scroll-area';
import { 
  Server, 
  Play, 
  Plus, 
  Trash2, 
  RefreshCw, 
  Database, 
  Users, 
  Shield, 
  Calendar,
  Terminal,
  CheckCircle,
  XCircle,
  Clock,
  Download,
  Settings,
  AlertTriangle
} from 'lucide-react';
import './App.css';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [servers, setServers] = useState([]);
  const [backupJobs, setBackupJobs] = useState([]);
  const [backupHistory, setBackupHistory] = useState([]);
  const [restoreJobs, setRestoreJobs] = useState([]);
  const [restoreHistory, setRestoreHistory] = useState([]);
  const [backupVersions, setBackupVersions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Server form state
  const [serverForm, setServerForm] = useState({
    name: '',
    hostname: '',
    username: '',
    password: '',
    port: 5985,
    use_https: false
  });

  // Backup job form state
  const [jobForm, setJobForm] = useState({
    server_id: '',
    name: '',
    backup_type: 'ad_objects',
    schedule: '0 2 * * *',
    destination_path: 'C:\\ADBackups'
  });

  // Restore job form state
  const [restoreForm, setRestoreForm] = useState({
    server_id: '',
    name: '',
    restore_type: 'ad_objects',
    backup_source: ''
  });
  // PowerShell execution state
  const [psForm, setPsForm] = useState({
    server_id: '',
    command: 'Get-Date',
    timeout: 300
  });
  const [psOutput, setPsOutput] = useState('');

  // AD data state
  const [adUsers, setAdUsers] = useState([]);
  const [adGroups, setAdGroups] = useState([]);

  useEffect(() => {
    fetchServers();
    fetchBackupJobs();
    fetchBackupHistory();
    fetchRestoreJobs();
    fetchRestoreHistory();
  }, []);

  const fetchServers = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/servers`);
      setServers(response.data);
    } catch (err) {
      setError('Failed to fetch servers');
    }
  };

  const fetchBackupJobs = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/backup-jobs`);
      setBackupJobs(response.data);
    } catch (err) {
      setError('Failed to fetch backup jobs');
    }
  };

  const fetchBackupHistory = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/backup-history`);
      setBackupHistory(response.data);
    } catch (err) {
      setError('Failed to fetch backup history');
    }
  };

  const fetchRestoreJobs = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/restore-jobs`);
      setRestoreJobs(response.data);
    } catch (err) {
      setError('Failed to fetch restore jobs');
    }
  };

  const fetchRestoreHistory = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/restore-history`);
      setRestoreHistory(response.data);
    } catch (err) {
      setError('Failed to fetch restore history');
    }
  };

  const fetchBackupVersions = async (serverId) => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/servers/${serverId}/backup-versions`);
      if (response.data.success) {
        setBackupVersions(response.data.versions);
      }
    } catch (err) {
      setError('Failed to fetch backup versions');
    }
  };

  const createServer = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await axios.post(`${API_BASE_URL}/api/servers`, serverForm);
      setSuccess('Server added successfully');
      setServerForm({
        name: '',
        hostname: '',
        username: '',
        password: '',
        port: 5985,
        use_https: false
      });
      fetchServers();
    } catch (err) {
      setError('Failed to add server: ' + (err.response?.data?.detail || err.message));
    }
    setLoading(false);
  };

  const testServer = async (serverId) => {
    setLoading(true);
    try {
      const response = await axios.post(`${API_BASE_URL}/api/servers/${serverId}/test`);
      if (response.data.success) {
        setSuccess('Server connection successful');
      } else {
        setError('Server connection failed: ' + response.data.error);
      }
      fetchServers();
    } catch (err) {
      setError('Failed to test server connection');
    }
    setLoading(false);
  };

  const deleteServer = async (serverId) => {
    if (!window.confirm('Are you sure you want to delete this server?')) return;
    
    try {
      await axios.delete(`${API_BASE_URL}/api/servers/${serverId}`);
      setSuccess('Server deleted successfully');
      fetchServers();
    } catch (err) {
      setError('Failed to delete server');
    }
  };

  const createBackupJob = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await axios.post(`${API_BASE_URL}/api/backup-jobs`, jobForm);
      setSuccess('Backup job created successfully');
      setJobForm({
        server_id: '',
        name: '',
        backup_type: 'ad_objects',
        schedule: '0 2 * * *',
        destination_path: 'C:\\ADBackups'
      });
      fetchBackupJobs();
    } catch (err) {
      setError('Failed to create backup job');
    }
    setLoading(false);
  };

  const runBackupJob = async (jobId) => {
    setLoading(true);
    try {
      const response = await axios.post(`${API_BASE_URL}/api/backup-jobs/${jobId}/run`);
      if (response.data.success) {
        setSuccess('Backup job completed successfully');
      } else {
        setError('Backup job failed: ' + response.data.error);
      }
      fetchBackupJobs();
      fetchBackupHistory();
    } catch (err) {
      setError('Failed to run backup job');
    }
    setLoading(false);
  };

  const createRestoreJob = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await axios.post(`${API_BASE_URL}/api/restore-jobs`, restoreForm);
      setSuccess('Restore job created successfully');
      setRestoreForm({
        server_id: '',
        name: '',
        restore_type: 'ad_objects',
        backup_source: ''
      });
      fetchRestoreJobs();
    } catch (err) {
      setError('Failed to create restore job');
    }
    setLoading(false);
  };

  const runRestoreJob = async (jobId) => {
    if (!window.confirm('Are you sure you want to run this restore? This may overwrite existing data.')) return;
    
    setLoading(true);
    try {
      const response = await axios.post(`${API_BASE_URL}/api/restore-jobs/${jobId}/run`);
      if (response.data.success) {
        setSuccess('Restore job completed successfully');
      } else {
        setError('Restore job failed: ' + response.data.error);
      }
      fetchRestoreJobs();
      fetchRestoreHistory();
    } catch (err) {
      setError('Failed to run restore job');
    }
    setLoading(false);
  };

  const executePowerShell = async (e) => {
    e.preventDefault();
    setLoading(true);
    setPsOutput('');
    try {
      const response = await axios.post(`${API_BASE_URL}/api/execute`, psForm);
      setPsOutput(JSON.stringify(response.data, null, 2));
    } catch (err) {
      setPsOutput('Error: ' + (err.response?.data?.detail || err.message));
    }
    setLoading(false);
  };

  const fetchADUsers = async (serverId) => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE_URL}/api/servers/${serverId}/ad/users`);
      if (response.data.success) {
        setAdUsers(response.data.users);
        setSuccess('AD Users fetched successfully');
      } else {
        setError('Failed to fetch AD users: ' + response.data.error);
      }
    } catch (err) {
      setError('Failed to fetch AD users');
    }
    setLoading(false);
  };

  const fetchADGroups = async (serverId) => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE_URL}/api/servers/${serverId}/ad/groups`);
      if (response.data.success) {
        setAdGroups(response.data.groups);
        setSuccess('AD Groups fetched successfully');
      } else {
        setError('Failed to fetch AD groups: ' + response.data.error);
      }
    } catch (err) {
      setError('Failed to fetch AD groups');
    }
    setLoading(false);
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'connected':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'connection_failed':
        return <XCircle className="h-4 w-4 text-red-500" />;
      case 'running':
        return <RefreshCw className="h-4 w-4 text-blue-500 animate-spin" />;
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'failed':
        return <XCircle className="h-4 w-4 text-red-500" />;
      default:
        return <Clock className="h-4 w-4 text-gray-500" />;
    }
  };

  const getStatusBadge = (status) => {
    const variants = {
      connected: 'default',
      connection_failed: 'destructive',
      running: 'secondary',
      completed: 'default',
      failed: 'destructive',
      scheduled: 'secondary'
    };
    
    return <Badge variant={variants[status] || 'outline'}>{status}</Badge>;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-100">
      <div className="container mx-auto p-6">
        {/* Header */}
        <div className="flex items-center gap-3 mb-8">
          <div className="p-3 bg-indigo-600 rounded-xl">
            <Shield className="h-8 w-8 text-white" />
          </div>
          <div>
            <h1 className="text-4xl font-bold text-slate-800">Active Directory Manager</h1>
            <p className="text-slate-600 mt-1">Web-based AD backup and management solution</p>
          </div>
        </div>

        {/* Alerts */}
        {error && (
          <Alert className="mb-4 border-red-200 bg-red-50">
            <AlertTriangle className="h-4 w-4 text-red-600" />
            <AlertDescription className="text-red-700">{error}</AlertDescription>
          </Alert>
        )}
        
        {success && (
          <Alert className="mb-4 border-green-200 bg-green-50">
            <CheckCircle className="h-4 w-4 text-green-600" />
            <AlertDescription className="text-green-700">{success}</AlertDescription>
          </Alert>
        )}

        <Tabs defaultValue="servers" className="space-y-6">
          <TabsList className="grid w-full grid-cols-6 bg-white shadow-sm border">
            <TabsTrigger value="servers" className="flex items-center gap-2">
              <Server className="h-4 w-4" />
              Servers
            </TabsTrigger>
            <TabsTrigger value="backups" className="flex items-center gap-2">
              <Database className="h-4 w-4" />
              Backups
            </TabsTrigger>
            <TabsTrigger value="restore" className="flex items-center gap-2">
              <RefreshCw className="h-4 w-4" />
              Restore
            </TabsTrigger>
            <TabsTrigger value="ad-management" className="flex items-center gap-2">
              <Users className="h-4 w-4" />
              AD Management
            </TabsTrigger>
            <TabsTrigger value="powershell" className="flex items-center gap-2">
              <Terminal className="h-4 w-4" />
              PowerShell
            </TabsTrigger>
            <TabsTrigger value="monitoring" className="flex items-center gap-2">
              <Calendar className="h-4 w-4" />
              Monitoring
            </TabsTrigger>
          </TabsList>

          {/* Servers Tab */}
          <TabsContent value="servers" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Add Server Form */}
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader className="bg-gradient-to-r from-indigo-500 to-purple-600 text-white rounded-t-lg">
                  <CardTitle className="flex items-center gap-2">
                    <Plus className="h-5 w-5" />
                    Add Windows Server
                  </CardTitle>
                  <CardDescription className="text-indigo-100">
                    Connect to Windows Server 2022 with WinRM
                  </CardDescription>
                </CardHeader>
                <CardContent className="p-6">
                  <form onSubmit={createServer} className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="name">Server Name</Label>
                        <Input
                          id="name"
                          value={serverForm.name}
                          onChange={(e) => setServerForm({...serverForm, name: e.target.value})}
                          required
                        />
                      </div>
                      <div>
                        <Label htmlFor="hostname">Hostname/IP</Label>
                        <Input
                          id="hostname"
                          value={serverForm.hostname}
                          onChange={(e) => setServerForm({...serverForm, hostname: e.target.value})}
                          required
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="username">Username</Label>
                        <Input
                          id="username"
                          value={serverForm.username}
                          onChange={(e) => setServerForm({...serverForm, username: e.target.value})}
                          required
                        />
                      </div>
                      <div>
                        <Label htmlFor="password">Password</Label>
                        <Input
                          id="password"
                          type="password"
                          value={serverForm.password}
                          onChange={(e) => setServerForm({...serverForm, password: e.target.value})}
                          required
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <Label htmlFor="port">WinRM Port</Label>
                        <Input
                          id="port"
                          type="number"
                          value={serverForm.port}
                          onChange={(e) => setServerForm({...serverForm, port: parseInt(e.target.value)})}
                        />
                      </div>
                      <div className="flex items-center space-x-2 mt-8">
                        <Switch
                          id="use_https"
                          checked={serverForm.use_https}
                          onCheckedChange={(checked) => setServerForm({...serverForm, use_https: checked})}
                        />
                        <Label htmlFor="use_https">Use HTTPS</Label>
                      </div>
                    </div>
                    <Button type="submit" disabled={loading} className="w-full bg-indigo-600 hover:bg-indigo-700">
                      {loading ? <RefreshCw className="h-4 w-4 animate-spin mr-2" /> : <Plus className="h-4 w-4 mr-2" />}
                      Add Server
                    </Button>
                  </form>
                </CardContent>
              </Card>

              {/* Servers List */}
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Server className="h-5 w-5" />
                    Connected Servers
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-80">
                    <div className="space-y-3">
                      {servers.map((server) => (
                        <div key={server.id} className="flex items-center justify-between p-4 bg-white rounded-lg border shadow-sm">
                          <div className="flex items-center gap-3">
                            {getStatusIcon(server.status)}
                            <div>
                              <div className="font-semibold">{server.name}</div>
                              <div className="text-sm text-gray-500">{server.hostname}:{server.port}</div>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            {getStatusBadge(server.status)}
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => testServer(server.id)}
                              disabled={loading}
                            >
                              <RefreshCw className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => deleteServer(server.id)}
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Backups Tab */}
          <TabsContent value="backups" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Create Backup Job */}
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader className="bg-gradient-to-r from-green-500 to-teal-600 text-white rounded-t-lg">
                  <CardTitle className="flex items-center gap-2">
                    <Plus className="h-5 w-5" />
                    Create Backup Job
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-6">
                  <form onSubmit={createBackupJob} className="space-y-4">
                    <div>
                      <Label htmlFor="job_server">Server</Label>
                      <Select value={jobForm.server_id} onValueChange={(value) => setJobForm({...jobForm, server_id: value})}>
                        <SelectTrigger>
                          <SelectValue placeholder="Select a server" />
                        </SelectTrigger>
                        <SelectContent>
                          {servers.filter(s => s.status === 'connected').map((server) => (
                            <SelectItem key={server.id} value={server.id}>{server.name}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label htmlFor="job_name">Job Name</Label>
                      <Input
                        id="job_name"
                        value={jobForm.name}
                        onChange={(e) => setJobForm({...jobForm, name: e.target.value})}
                        required
                      />
                    </div>
                    <div>
                      <Label htmlFor="backup_type">Backup Type</Label>
                      <Select value={jobForm.backup_type} onValueChange={(value) => setJobForm({...jobForm, backup_type: value})}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="system_state">System State</SelectItem>
                          <SelectItem value="ad_objects">AD Objects Only</SelectItem>
                          <SelectItem value="full">Full Backup</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label htmlFor="destination">Destination Path</Label>
                      <Input
                        id="destination"
                        value={jobForm.destination_path}
                        onChange={(e) => setJobForm({...jobForm, destination_path: e.target.value})}
                        required
                      />
                    </div>
                    <div>
                      <Label htmlFor="schedule">Schedule (Cron)</Label>
                      <Input
                        id="schedule"
                        value={jobForm.schedule}
                        onChange={(e) => setJobForm({...jobForm, schedule: e.target.value})}
                        placeholder="0 2 * * * (Daily at 2 AM)"
                        required
                      />
                    </div>
                    <Button type="submit" disabled={loading} className="w-full bg-green-600 hover:bg-green-700">
                      {loading ? <RefreshCw className="h-4 w-4 animate-spin mr-2" /> : <Plus className="h-4 w-4 mr-2" />}
                      Create Job
                    </Button>
                  </form>
                </CardContent>
              </Card>

              {/* Backup Jobs List */}
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Database className="h-5 w-5" />
                    Backup Jobs
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-80">
                    <div className="space-y-3">
                      {backupJobs.map((job) => (
                        <div key={job.id} className="p-4 bg-white rounded-lg border shadow-sm">
                          <div className="flex items-center justify-between mb-2">
                            <div className="font-semibold">{job.name}</div>
                            {getStatusBadge(job.status)}
                          </div>
                          <div className="text-sm text-gray-500 space-y-1">
                            <div>Type: {job.backup_type}</div>
                            <div>Schedule: {job.schedule}</div>
                            <div>Path: {job.destination_path}</div>
                          </div>
                          <div className="flex gap-2 mt-3">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => runBackupJob(job.id)}
                              disabled={loading}
                            >
                              <Play className="h-4 w-4 mr-1" />
                              Run Now
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Restore Tab */}
          <TabsContent value="restore" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Create Restore Job */}
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader className="bg-gradient-to-r from-orange-500 to-red-600 text-white rounded-t-lg">
                  <CardTitle className="flex items-center gap-2">
                    <RefreshCw className="h-5 w-5" />
                    Create Restore Job
                  </CardTitle>
                  <CardDescription className="text-orange-100">
                    Restore from backup versions
                  </CardDescription>
                </CardHeader>
                <CardContent className="p-6">
                  <form onSubmit={createRestoreJob} className="space-y-4">
                    <div>
                      <Label htmlFor="restore_server">Server</Label>
                      <Select 
                        value={restoreForm.server_id} 
                        onValueChange={(value) => {
                          setRestoreForm({...restoreForm, server_id: value});
                          fetchBackupVersions(value);
                        }}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Select a server" />
                        </SelectTrigger>
                        <SelectContent>
                          {servers.filter(s => s.status === 'connected').map((server) => (
                            <SelectItem key={server.id} value={server.id}>{server.name}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label htmlFor="restore_name">Restore Job Name</Label>
                      <Input
                        id="restore_name"
                        value={restoreForm.name}
                        onChange={(e) => setRestoreForm({...restoreForm, name: e.target.value})}
                        placeholder="e.g., Emergency Restore - Jan 2025"
                        required
                      />
                    </div>
                    <div>
                      <Label htmlFor="restore_type">Restore Type</Label>
                      <Select value={restoreForm.restore_type} onValueChange={(value) => setRestoreForm({...restoreForm, restore_type: value})}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="system_state">System State</SelectItem>
                          <SelectItem value="ad_objects">AD Objects Only</SelectItem>
                          <SelectItem value="full">Full Restore</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label htmlFor="backup_source">Backup Source Path</Label>
                      <Input
                        id="backup_source"
                        value={restoreForm.backup_source}
                        onChange={(e) => setRestoreForm({...restoreForm, backup_source: e.target.value})}
                        placeholder="C:\ADBackups\2025-01-11_120000"
                        required
                      />
                      <p className="text-sm text-gray-500 mt-1">Path to the backup folder containing the restore files</p>
                    </div>
                    
                    {/* Available Backups for Selected Server */}
                    {backupVersions.length > 0 && (
                      <div>
                        <Label>Available Backup Versions</Label>
                        <ScrollArea className="h-32 mt-2 border rounded">
                          <div className="space-y-2 p-2">
                            {backupVersions.map((version, index) => (
                              <div 
                                key={index} 
                                className="flex items-center justify-between p-2 bg-gray-50 rounded cursor-pointer hover:bg-gray-100"
                                onClick={() => setRestoreForm({...restoreForm, backup_source: version.path})}
                              >
                                <div className="flex-1">
                                  <div className="font-medium text-sm">{version.job_name}</div>
                                  <div className="text-xs text-gray-500">
                                    {new Date(version.date).toLocaleString()} - {version.type}
                                  </div>
                                </div>
                                <Badge variant="outline" className="text-xs">{version.status}</Badge>
                              </div>
                            ))}
                          </div>
                        </ScrollArea>
                      </div>
                    )}
                    
                    <Button type="submit" disabled={loading} className="w-full bg-orange-600 hover:bg-orange-700">
                      {loading ? <RefreshCw className="h-4 w-4 animate-spin mr-2" /> : <Plus className="h-4 w-4 mr-2" />}
                      Create Restore Job
                    </Button>
                  </form>
                </CardContent>
              </Card>

              {/* Restore Jobs List */}
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <RefreshCw className="h-5 w-5" />
                    Restore Jobs
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-80">
                    <div className="space-y-3">
                      {restoreJobs.map((job) => (
                        <div key={job.id} className="p-4 bg-white rounded-lg border shadow-sm">
                          <div className="flex items-center justify-between mb-2">
                            <div className="font-semibold">{job.name}</div>
                            {getStatusBadge(job.status)}
                          </div>
                          <div className="text-sm text-gray-500 space-y-1">
                            <div>Type: {job.restore_type}</div>
                            <div>Source: {job.backup_source}</div>
                            <div>Created: {new Date(job.created_at).toLocaleString()}</div>
                            {job.started_at && (
                              <div>Started: {new Date(job.started_at).toLocaleString()}</div>
                            )}
                          </div>
                          <div className="flex gap-2 mt-3">
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => runRestoreJob(job.id)}
                              disabled={loading || job.status === 'running'}
                              className="border-orange-200 text-orange-700 hover:bg-orange-50"
                            >
                              <Play className="h-4 w-4 mr-1" />
                              {job.status === 'running' ? 'Running...' : 'Run Restore'}
                            </Button>
                          </div>
                        </div>
                      ))}
                      {restoreJobs.length === 0 && (
                        <div className="text-center py-8 text-gray-500">
                          <RefreshCw className="h-12 w-12 mx-auto mb-4 opacity-30" />
                          <p>No restore jobs created yet</p>
                          <p className="text-sm">Create a restore job to recover from backups</p>
                        </div>
                      )}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </div>

            {/* Restore History */}
            <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Calendar className="h-5 w-5" />
                  Restore History
                </CardTitle>
                <CardDescription>
                  Track all restore operations and their results
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-96">
                  <div className="space-y-3">
                    {restoreHistory.map((history) => (
                      <div key={history.id} className="p-4 bg-white rounded-lg border shadow-sm">
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center gap-2">
                            {getStatusIcon(history.status)}
                            <span className="font-semibold">Restore Operation</span>
                          </div>
                          {getStatusBadge(history.status)}
                        </div>
                        <div className="text-sm text-gray-500 space-y-1">
                          <div>Type: {history.restore_type}</div>
                          <div>Source: {history.backup_source}</div>
                          <div>Started: {new Date(history.start_time).toLocaleString()}</div>
                          {history.end_time && (
                            <div>Completed: {new Date(history.end_time).toLocaleString()}</div>
                          )}
                          {history.error_message && (
                            <div className="text-red-600">Error: {history.error_message}</div>
                          )}
                        </div>
                        {history.output && (
                          <Dialog>
                            <DialogTrigger asChild>
                              <Button variant="outline" size="sm" className="mt-2">
                                <Download className="h-4 w-4 mr-1" />
                                View Details
                              </Button>
                            </DialogTrigger>
                            <DialogContent className="max-w-4xl">
                              <DialogHeader>
                                <DialogTitle>Restore Operation Details</DialogTitle>
                                <DialogDescription>
                                  {history.restore_type} restore from {history.backup_source}
                                </DialogDescription>
                              </DialogHeader>
                              <Textarea
                                value={history.output}
                                readOnly
                                rows={20}
                                className="font-mono text-sm"
                              />
                            </DialogContent>
                          </Dialog>
                        )}
                      </div>
                    ))}
                    {restoreHistory.length === 0 && (
                      <div className="text-center py-8 text-gray-500">
                        <Calendar className="h-12 w-12 mx-auto mb-4 opacity-30" />
                        <p>No restore operations performed yet</p>
                        <p className="text-sm">Restore history will appear here after running restore jobs</p>
                      </div>
                    )}
                  </div>
                </ScrollArea>
              </CardContent>
            </Card>
          </TabsContent>

          {/* AD Management Tab */}
          <TabsContent value="ad-management" className="space-y-6">
            <div className="grid grid-cols-1 gap-6">
              <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
                <CardHeader className="bg-gradient-to-r from-blue-500 to-cyan-600 text-white rounded-t-lg">
                  <CardTitle className="flex items-center gap-2">
                    <Users className="h-5 w-5" />
                    Active Directory Management
                  </CardTitle>
                  <CardDescription className="text-blue-100">
                    Manage AD users and groups remotely
                  </CardDescription>
                </CardHeader>
                <CardContent className="p-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                      <Label htmlFor="ad_server">Select Server</Label>
                      <Select onValueChange={(value) => {
                        fetchADUsers(value);
                        fetchADGroups(value);
                      }}>
                        <SelectTrigger className="mb-4">
                          <SelectValue placeholder="Select a server" />
                        </SelectTrigger>
                        <SelectContent>
                          {servers.filter(s => s.status === 'connected').map((server) => (
                            <SelectItem key={server.id} value={server.id}>{server.name}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  </div>

                  <Tabs defaultValue="users" className="mt-6">
                    <TabsList>
                      <TabsTrigger value="users">Users ({adUsers.length})</TabsTrigger>
                      <TabsTrigger value="groups">Groups ({adGroups.length})</TabsTrigger>
                    </TabsList>

                    <TabsContent value="users">
                      <ScrollArea className="h-96 mt-4">
                        <div className="space-y-2">
                          {adUsers.map((user, index) => (
                            <div key={index} className="flex items-center justify-between p-3 bg-white rounded-lg border">
                              <div>
                                <div className="font-medium">{user.display_name || user.username}</div>
                                <div className="text-sm text-gray-500">{user.email}</div>
                              </div>
                              <div className="flex items-center gap-2">
                                {getStatusBadge(user.enabled ? 'enabled' : 'disabled')}
                              </div>
                            </div>
                          ))}
                        </div>
                      </ScrollArea>
                    </TabsContent>

                    <TabsContent value="groups">
                      <ScrollArea className="h-96 mt-4">
                        <div className="space-y-2">
                          {adGroups.map((group, index) => (
                            <div key={index} className="flex items-center justify-between p-3 bg-white rounded-lg border">
                              <div>
                                <div className="font-medium">{group.Name}</div>
                                <div className="text-sm text-gray-500">{group.Description}</div>
                              </div>
                              <div className="flex items-center gap-2">
                                <Badge variant="outline">{group.GroupScope}</Badge>
                                <Badge variant="secondary">{group.MemberCount} members</Badge>
                              </div>
                            </div>
                          ))}
                        </div>
                      </ScrollArea>
                    </TabsContent>
                  </Tabs>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* PowerShell Tab */}
          <TabsContent value="powershell" className="space-y-6">
            <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
              <CardHeader className="bg-gradient-to-r from-purple-500 to-pink-600 text-white rounded-t-lg">
                <CardTitle className="flex items-center gap-2">
                  <Terminal className="h-5 w-5" />
                  Remote PowerShell Executor
                </CardTitle>
                <CardDescription className="text-purple-100">
                  Execute PowerShell commands remotely via WinRM
                </CardDescription>
              </CardHeader>
              <CardContent className="p-6">
                <form onSubmit={executePowerShell} className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <Label htmlFor="ps_server">Server</Label>
                      <Select value={psForm.server_id} onValueChange={(value) => setPsForm({...psForm, server_id: value})}>
                        <SelectTrigger>
                          <SelectValue placeholder="Select a server" />
                        </SelectTrigger>
                        <SelectContent>
                          {servers.filter(s => s.status === 'connected').map((server) => (
                            <SelectItem key={server.id} value={server.id}>{server.name}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label htmlFor="timeout">Timeout (seconds)</Label>
                      <Input
                        id="timeout"
                        type="number"
                        value={psForm.timeout}
                        onChange={(e) => setPsForm({...psForm, timeout: parseInt(e.target.value)})}
                      />
                    </div>
                  </div>
                  <div>
                    <Label htmlFor="command">PowerShell Command</Label>
                    <Textarea
                      id="command"
                      value={psForm.command}
                      onChange={(e) => setPsForm({...psForm, command: e.target.value})}
                      rows={4}
                      placeholder="Get-Date"
                      required
                    />
                  </div>
                  <Button type="submit" disabled={loading} className="bg-purple-600 hover:bg-purple-700">
                    {loading ? <RefreshCw className="h-4 w-4 animate-spin mr-2" /> : <Play className="h-4 w-4 mr-2" />}
                    Execute
                  </Button>
                </form>

                {psOutput && (
                  <div className="mt-6">
                    <Label>Output</Label>
                    <Textarea
                      value={psOutput}
                      readOnly
                      rows={10}
                      className="font-mono text-sm bg-gray-50"
                    />
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Monitoring Tab */}
          <TabsContent value="monitoring" className="space-y-6">
            <Card className="shadow-lg border-0 bg-white/70 backdrop-blur-sm">
              <CardHeader className="bg-gradient-to-r from-indigo-500 to-purple-600 text-white rounded-t-lg">
                <CardTitle className="flex items-center gap-2">
                  <Calendar className="h-5 w-5" />
                  Operations History & Monitoring
                </CardTitle>
                <CardDescription className="text-indigo-100">
                  Track all backup and restore operations
                </CardDescription>
              </CardHeader>
              <CardContent className="p-6">
                <Tabs defaultValue="backup-history" className="mt-4">
                  <TabsList className="grid w-full grid-cols-2">
                    <TabsTrigger value="backup-history">Backup History ({backupHistory.length})</TabsTrigger>
                    <TabsTrigger value="restore-history">Restore History ({restoreHistory.length})</TabsTrigger>
                  </TabsList>

                  <TabsContent value="backup-history">
                    <ScrollArea className="h-96 mt-4">
                      <div className="space-y-3">
                        {backupHistory.map((history) => (
                          <div key={history.id} className="p-4 bg-white rounded-lg border shadow-sm">
                            <div className="flex items-center justify-between mb-2">
                              <div className="flex items-center gap-2">
                                {getStatusIcon(history.status)}
                                <span className="font-semibold">Backup Operation</span>
                              </div>
                              {getStatusBadge(history.status)}
                            </div>
                            <div className="text-sm text-gray-500 space-y-1">
                              <div>Started: {new Date(history.start_time).toLocaleString()}</div>
                              {history.end_time && (
                                <div>Completed: {new Date(history.end_time).toLocaleString()}</div>
                              )}
                              {history.error_message && (
                                <div className="text-red-600">Error: {history.error_message}</div>
                              )}
                            </div>
                            {history.output && (
                              <Dialog>
                                <DialogTrigger asChild>
                                  <Button variant="outline" size="sm" className="mt-2">
                                    <Download className="h-4 w-4 mr-1" />
                                    View Output
                                  </Button>
                                </DialogTrigger>
                                <DialogContent className="max-w-4xl">
                                  <DialogHeader>
                                    <DialogTitle>Backup Output</DialogTitle>
                                  </DialogHeader>
                                  <Textarea
                                    value={history.output}
                                    readOnly
                                    rows={20}
                                    className="font-mono text-sm"
                                  />
                                </DialogContent>
                              </Dialog>
                            )}
                          </div>
                        ))}
                        {backupHistory.length === 0 && (
                          <div className="text-center py-8 text-gray-500">
                            <Database className="h-12 w-12 mx-auto mb-4 opacity-30" />
                            <p>No backup operations performed yet</p>
                          </div>
                        )}
                      </div>
                    </ScrollArea>
                  </TabsContent>

                  <TabsContent value="restore-history">
                    <ScrollArea className="h-96 mt-4">
                      <div className="space-y-3">
                        {restoreHistory.map((history) => (
                          <div key={history.id} className="p-4 bg-white rounded-lg border shadow-sm">
                            <div className="flex items-center justify-between mb-2">
                              <div className="flex items-center gap-2">
                                {getStatusIcon(history.status)}
                                <span className="font-semibold">Restore Operation</span>
                              </div>
                              {getStatusBadge(history.status)}
                            </div>
                            <div className="text-sm text-gray-500 space-y-1">
                              <div>Type: {history.restore_type}</div>
                              <div>Source: {history.backup_source}</div>
                              <div>Started: {new Date(history.start_time).toLocaleString()}</div>
                              {history.end_time && (
                                <div>Completed: {new Date(history.end_time).toLocaleString()}</div>
                              )}
                              {history.error_message && (
                                <div className="text-red-600">Error: {history.error_message}</div>
                              )}
                            </div>
                            {history.output && (
                              <Dialog>
                                <DialogTrigger asChild>
                                  <Button variant="outline" size="sm" className="mt-2">
                                    <Download className="h-4 w-4 mr-1" />
                                    View Details
                                  </Button>
                                </DialogTrigger>
                                <DialogContent className="max-w-4xl">
                                  <DialogHeader>
                                    <DialogTitle>Restore Operation Details</DialogTitle>
                                  </DialogHeader>
                                  <Textarea
                                    value={history.output}
                                    readOnly
                                    rows={20}
                                    className="font-mono text-sm"
                                  />
                                </DialogContent>
                              </Dialog>
                            )}
                          </div>
                        ))}
                        {restoreHistory.length === 0 && (
                          <div className="text-center py-8 text-gray-500">
                            <RefreshCw className="h-12 w-12 mx-auto mb-4 opacity-30" />
                            <p>No restore operations performed yet</p>
                          </div>
                        )}
                      </div>
                    </ScrollArea>
                  </TabsContent>
                </Tabs>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

export default App;