import React, { useState, useEffect } from 'react';
import {
  Grid,
  Paper,
  Typography,
  Box,
  Card,
  CardContent,
  CircularProgress,
} from '@mui/material';
import {
  Computer as ComputerIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Schedule as ScheduleIcon,
} from '@mui/icons-material';
import api from '../services/api';

function Dashboard() {
  const [stats, setStats] = useState({
    total: 0,
    active: 0,
    provisioning: 0,
    error: 0,
  });
  const [loading, setLoading] = useState(true);
  const [recentTasks, setRecentTasks] = useState([]);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000); // Refresh every 5 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    try {
      const [envsRes, tasksRes] = await Promise.all([
        api.get('/environments'),
        api.get('/tasks?limit=5'),
      ]);

      const environments = envsRes.data;
      const stats = {
        total: environments.length,
        active: environments.filter((e) => e.status === 'active').length,
        provisioning: environments.filter((e) => e.status === 'provisioning').length,
        error: environments.filter((e) => e.status === 'error').length,
      };

      setStats(stats);
      setRecentTasks(tasksRes.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
      setLoading(false);
    }
  };

  const StatCard = ({ title, value, icon, color }) => (
    <Card>
      <CardContent>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Box>
            <Typography color="textSecondary" gutterBottom variant="body2">
              {title}
            </Typography>
            <Typography variant="h4">{value}</Typography>
          </Box>
          <Box sx={{ color: color }}>{icon}</Box>
        </Box>
      </CardContent>
    </Card>
  );

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Dashboard
      </Typography>

      <Grid container spacing={3} sx={{ mt: 1 }}>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Total Environments"
            value={stats.total}
            icon={<ComputerIcon sx={{ fontSize: 40 }} />}
            color="primary.main"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Active"
            value={stats.active}
            icon={<CheckCircleIcon sx={{ fontSize: 40 }} />}
            color="success.main"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Provisioning"
            value={stats.provisioning}
            icon={<ScheduleIcon sx={{ fontSize: 40 }} />}
            color="warning.main"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <StatCard
            title="Errors"
            value={stats.error}
            icon={<ErrorIcon sx={{ fontSize: 40 }} />}
            color="error.main"
          />
        </Grid>

        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Recent Tasks
            </Typography>
            {recentTasks.length === 0 ? (
              <Typography color="textSecondary">No recent tasks</Typography>
            ) : (
              <Box sx={{ mt: 2 }}>
                {recentTasks.map((task) => (
                  <Box
                    key={task.id}
                    sx={{
                      p: 2,
                      mb: 1,
                      border: '1px solid',
                      borderColor: 'divider',
                      borderRadius: 1,
                    }}
                  >
                    <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                      <Typography variant="body1" fontWeight="bold">
                        {task.task_type}
                      </Typography>
                      <Typography
                        variant="body2"
                        color={
                          task.status === 'completed'
                            ? 'success.main'
                            : task.status === 'failed'
                            ? 'error.main'
                            : 'text.secondary'
                        }
                      >
                        {task.status}
                      </Typography>
                    </Box>
                    {task.message && (
                      <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                        {task.message}
                      </Typography>
                    )}
                    {task.progress > 0 && (
                      <Box sx={{ mt: 1 }}>
                        <Box
                          sx={{
                            width: '100%',
                            height: 8,
                            bgcolor: 'grey.200',
                            borderRadius: 1,
                            overflow: 'hidden',
                          }}
                        >
                          <Box
                            sx={{
                              width: `${task.progress}%`,
                              height: '100%',
                              bgcolor: 'primary.main',
                            }}
                          />
                        </Box>
                      </Box>
                    )}
                  </Box>
                ))}
              </Box>
            )}
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
}

export default Dashboard;

