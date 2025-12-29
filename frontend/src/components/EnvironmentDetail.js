import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Paper,
  Typography,
  Grid,
  Button,
  Chip,
  CircularProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Alert,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  CameraAlt as SnapshotIcon,
  Restore as RollbackIcon,
} from '@mui/icons-material';
import api from '../services/api';

function EnvironmentDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [environment, setEnvironment] = useState(null);
  const [snapshots, setSnapshots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [snapshotDialogOpen, setSnapshotDialogOpen] = useState(false);
  const [rollbackDialogOpen, setRollbackDialogOpen] = useState(false);
  const [selectedSnapshot, setSelectedSnapshot] = useState(null);
  const [newSnapshot, setNewSnapshot] = useState({ name: '', description: '' });

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, [id]);

  const fetchData = async () => {
    try {
      const [envRes, snapshotsRes] = await Promise.all([
        api.get(`/environments/${id}`),
        api.get(`/environments/${id}/snapshots`),
      ]);
      setEnvironment(envRes.data);
      setSnapshots(snapshotsRes.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching environment details:', error);
      setLoading(false);
    }
  };

  const handleCreateSnapshot = async () => {
    try {
      await api.post(`/environments/${id}/snapshot`, newSnapshot);
      setSnapshotDialogOpen(false);
      setNewSnapshot({ name: '', description: '' });
      fetchData();
    } catch (error) {
      console.error('Error creating snapshot:', error);
      alert('Failed to create snapshot');
    }
  };

  const handleRollback = async () => {
    if (!selectedSnapshot) return;
    try {
      await api.post(`/environments/${id}/rollback`, {
        snapshot_id: selectedSnapshot.id,
      });
      setRollbackDialogOpen(false);
      setSelectedSnapshot(null);
      fetchData();
    } catch (error) {
      console.error('Error rolling back:', error);
      alert('Failed to rollback environment');
    }
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (!environment) {
    return (
      <Box>
        <Alert severity="error">Environment not found</Alert>
      </Box>
    );
  }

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

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
        <Button
          startIcon={<ArrowBackIcon />}
          onClick={() => navigate('/environments')}
          sx={{ mr: 2 }}
        >
          Back
        </Button>
        <Typography variant="h4">{environment.name}</Typography>
        <Chip
          label={environment.status}
          color={getStatusColor(environment.status)}
          sx={{ ml: 2 }}
        />
      </Box>

      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Environment Details
            </Typography>
            <Box sx={{ mt: 2 }}>
              <Typography variant="body2" color="text.secondary">
                Description
              </Typography>
              <Typography variant="body1" sx={{ mb: 2 }}>
                {environment.description || 'No description'}
              </Typography>

              <Typography variant="body2" color="text.secondary">
                VM ID
              </Typography>
              <Typography variant="body1" sx={{ mb: 2 }}>
                {environment.vm_id || '-'}
              </Typography>

              <Typography variant="body2" color="text.secondary">
                IP Address
              </Typography>
              <Typography variant="body1" sx={{ mb: 2 }}>
                {environment.vm_ip || '-'}
              </Typography>

              <Typography variant="body2" color="text.secondary">
                Domain
              </Typography>
              <Typography variant="body1" sx={{ mb: 2 }}>
                {environment.virtualmin_domain || '-'}
              </Typography>

              <Typography variant="body2" color="text.secondary">
                Created
              </Typography>
              <Typography variant="body1">
                {environment.created_at
                  ? new Date(environment.created_at).toLocaleString()
                  : '-'}
              </Typography>
            </Box>
          </Paper>
        </Grid>

        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
              <Typography variant="h6">Snapshots</Typography>
              <Button
                variant="outlined"
                size="small"
                startIcon={<SnapshotIcon />}
                onClick={() => setSnapshotDialogOpen(true)}
              >
                Create Snapshot
              </Button>
            </Box>

            <TableContainer>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Created</TableCell>
                    <TableCell align="right">Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {snapshots.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={4} align="center">
                        No snapshots
                      </TableCell>
                    </TableRow>
                  ) : (
                    snapshots.map((snapshot) => (
                      <TableRow key={snapshot.id}>
                        <TableCell>{snapshot.name}</TableCell>
                        <TableCell>
                          <Chip
                            label={snapshot.status}
                            size="small"
                            color={
                              snapshot.status === 'ready' ? 'success' : 'default'
                            }
                          />
                        </TableCell>
                        <TableCell>
                          {snapshot.created_at
                            ? new Date(snapshot.created_at).toLocaleString()
                            : '-'}
                        </TableCell>
                        <TableCell align="right">
                          {snapshot.status === 'ready' && (
                            <Button
                              size="small"
                              startIcon={<RollbackIcon />}
                              onClick={() => {
                                setSelectedSnapshot(snapshot);
                                setRollbackDialogOpen(true);
                              }}
                            >
                              Rollback
                            </Button>
                          )}
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </Grid>
      </Grid>

      <Dialog
        open={snapshotDialogOpen}
        onClose={() => setSnapshotDialogOpen(false)}
      >
        <DialogTitle>Create Snapshot</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Name"
            fullWidth
            variant="outlined"
            value={newSnapshot.name}
            onChange={(e) =>
              setNewSnapshot({ ...newSnapshot, name: e.target.value })
            }
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            label="Description"
            fullWidth
            multiline
            rows={3}
            variant="outlined"
            value={newSnapshot.description}
            onChange={(e) =>
              setNewSnapshot({ ...newSnapshot, description: e.target.value })
            }
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSnapshotDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleCreateSnapshot} variant="contained">
            Create
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={rollbackDialogOpen}
        onClose={() => setRollbackDialogOpen(false)}
      >
        <DialogTitle>Rollback to Snapshot</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            This will rollback the environment to the selected snapshot. All
            changes after this snapshot will be lost.
          </Alert>
          <Typography>
            Rollback to: <strong>{selectedSnapshot?.name}</strong>?
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRollbackDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleRollback} variant="contained" color="error">
            Rollback
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default EnvironmentDetail;

