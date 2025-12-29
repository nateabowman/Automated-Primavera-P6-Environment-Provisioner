import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  CircularProgress,
  Menu,
  MenuItem,
} from '@mui/material';
import {
  Add as AddIcon,
  MoreVert as MoreVertIcon,
  Delete as DeleteIcon,
  ContentCopy as CloneIcon,
  Refresh as RebuildIcon,
  CameraAlt as SnapshotIcon,
} from '@mui/icons-material';
import api from '../services/api';

function Environments() {
  const [environments, setEnvironments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [menuAnchor, setMenuAnchor] = useState(null);
  const [selectedEnv, setSelectedEnv] = useState(null);
  const navigate = useNavigate();

  const [newEnv, setNewEnv] = useState({
    name: '',
    description: '',
  });

  useEffect(() => {
    fetchEnvironments();
    const interval = setInterval(fetchEnvironments, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchEnvironments = async () => {
    try {
      const response = await api.get('/environments');
      setEnvironments(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching environments:', error);
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    try {
      await api.post('/environments', newEnv);
      setCreateDialogOpen(false);
      setNewEnv({ name: '', description: '' });
      fetchEnvironments();
    } catch (error) {
      console.error('Error creating environment:', error);
      alert('Failed to create environment');
    }
  };

  const handleMenuOpen = (event, env) => {
    setMenuAnchor(event.currentTarget);
    setSelectedEnv(env);
  };

  const handleMenuClose = () => {
    setMenuAnchor(null);
    setSelectedEnv(null);
  };

  const handleClone = async () => {
    if (!selectedEnv) return;
    try {
      await api.post(`/environments/${selectedEnv.id}/clone`, {
        name: `${selectedEnv.name}_clone`,
        description: `Cloned from ${selectedEnv.name}`,
      });
      handleMenuClose();
      fetchEnvironments();
    } catch (error) {
      console.error('Error cloning environment:', error);
      alert('Failed to clone environment');
    }
  };

  const handleRebuild = async () => {
    if (!selectedEnv) return;
    try {
      await api.post(`/environments/${selectedEnv.id}/rebuild`);
      handleMenuClose();
      fetchEnvironments();
    } catch (error) {
      console.error('Error rebuilding environment:', error);
      alert('Failed to rebuild environment');
    }
  };

  const handleDelete = async () => {
    if (!selectedEnv) return;
    if (!window.confirm(`Are you sure you want to delete ${selectedEnv.name}?`)) {
      return;
    }
    try {
      await api.delete(`/environments/${selectedEnv.id}`);
      handleMenuClose();
      fetchEnvironments();
    } catch (error) {
      console.error('Error deleting environment:', error);
      alert('Failed to delete environment');
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active':
        return 'success';
      case 'provisioning':
        return 'warning';
      case 'error':
        return 'error';
      default:
        return 'default';
    }
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
        <Typography variant="h4">Environments</Typography>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={() => setCreateDialogOpen(true)}
        >
          Create Environment
        </Button>
      </Box>

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>VM ID</TableCell>
              <TableCell>IP Address</TableCell>
              <TableCell>Domain</TableCell>
              <TableCell>Created</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {environments.map((env) => (
              <TableRow
                key={env.id}
                hover
                sx={{ cursor: 'pointer' }}
                onClick={() => navigate(`/environments/${env.id}`)}
              >
                <TableCell>{env.name}</TableCell>
                <TableCell>
                  <Chip
                    label={env.status}
                    color={getStatusColor(env.status)}
                    size="small"
                  />
                </TableCell>
                <TableCell>{env.vm_id || '-'}</TableCell>
                <TableCell>{env.vm_ip || '-'}</TableCell>
                <TableCell>{env.virtualmin_domain || '-'}</TableCell>
                <TableCell>
                  {env.created_at
                    ? new Date(env.created_at).toLocaleDateString()
                    : '-'}
                </TableCell>
                <TableCell align="right" onClick={(e) => e.stopPropagation()}>
                  <IconButton
                    size="small"
                    onClick={(e) => handleMenuOpen(e, env)}
                  >
                    <MoreVertIcon />
                  </IconButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Menu
        anchorEl={menuAnchor}
        open={Boolean(menuAnchor)}
        onClose={handleMenuClose}
      >
        <MenuItem onClick={handleClone}>
          <CloneIcon sx={{ mr: 1 }} fontSize="small" />
          Clone
        </MenuItem>
        <MenuItem onClick={handleRebuild}>
          <RebuildIcon sx={{ mr: 1 }} fontSize="small" />
          Rebuild
        </MenuItem>
        <MenuItem onClick={() => navigate(`/environments/${selectedEnv?.id}`)}>
          <SnapshotIcon sx={{ mr: 1 }} fontSize="small" />
          Snapshots
        </MenuItem>
        <MenuItem onClick={handleDelete} sx={{ color: 'error.main' }}>
          <DeleteIcon sx={{ mr: 1 }} fontSize="small" />
          Delete
        </MenuItem>
      </Menu>

      <Dialog open={createDialogOpen} onClose={() => setCreateDialogOpen(false)}>
        <DialogTitle>Create New Environment</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Name"
            fullWidth
            variant="outlined"
            value={newEnv.name}
            onChange={(e) => setNewEnv({ ...newEnv, name: e.target.value })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            label="Description"
            fullWidth
            multiline
            rows={3}
            variant="outlined"
            value={newEnv.description}
            onChange={(e) =>
              setNewEnv({ ...newEnv, description: e.target.value })
            }
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleCreate} variant="contained">
            Create
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default Environments;

