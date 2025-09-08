import React, { useState } from 'react';
import {
  Box,
  Button,
  TextField,
  Typography,
  Paper,
  Container,
  Alert,
  Snackbar,
  CircularProgress,
  Link,
} from '@mui/material';
import WhatsAppIcon from '@mui/icons-material/WhatsApp';
import axios from 'axios';
import { API_ENDPOINTS } from '../../config';
import { API_BASE_URL } from '../../config';

const WhatsAppSender: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [prompt, setPrompt] = useState('');
  const [sector, setSector] = useState('');
  const [state, setState] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [notification, setNotification] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'error' | 'info';
  }>({
    open: false,
    message: '',
    severity: 'info',
  });
  const [lastError, setLastError] = useState<string | null>(null);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files && event.target.files[0]) {
      setFile(event.target.files[0]);
    }
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setIsLoading(true);
    setLastError(null);

    try {
      const formData = new FormData();
      if (file) {
        formData.append('recipients_csv', file);
      }
      formData.append('prompt', prompt);
      formData.append('sector', sector);
      formData.append('state', state);

      const response = await axios.post(API_ENDPOINTS.SEND_WHATSAPP, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      setNotification({
        open: true,
        message: `${response.data.message || 'WhatsApp messages sent'} successfully!`,
        severity: 'success',
      });
    } catch (error: any) {
      console.error('Error sending WhatsApp:', error);
      
      let errorMessage = '';
      
      if (error.response) {
        errorMessage = error.response.data?.detail || 
                      error.response.data?.message || 
                      `Server error: ${error.response.status}`;
      } else if (error.request) {
        errorMessage = 'No response from server. Please check that the backend is running.';
      } else {
        errorMessage = `Error: ${error.message}`;
      }
      
      setLastError(errorMessage);
      setNotification({
        open: true,
        message: errorMessage,
        severity: 'error',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleCloseNotification = () => {
    setNotification({ ...notification, open: false });
  };

  return (
    <Container maxWidth="md">
      <Paper elevation={3} sx={{ p: 4, mt: 4 }}>
        <Box component="form" onSubmit={handleSubmit} sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
            <WhatsAppIcon color="primary" sx={{ fontSize: 30 }} />
            <Typography variant="h4" component="h1">
              AI-Powered WhatsApp Sender
            </Typography>
          </Box>

          <Box>
            <Typography variant="subtitle1" gutterBottom>
              Upload Recipients CSV (must contain Mobile column)
            </Typography>
            <Button
              variant="contained"
              component="label"
              sx={{ mr: 2 }}
            >
              Choose File
              <input
                type="file"
                hidden
                accept=".csv"
                onChange={handleFileChange}
              />
            </Button>
            <Typography variant="body2" component="span" color="textSecondary">
              {file ? file.name : 'No file chosen'}
            </Typography>
          </Box>

          <Box>
            <Typography variant="subtitle1" gutterBottom>
              AI Prompt Instructions
            </Typography>
            <TextField
              fullWidth
              multiline
              rows={4}
              placeholder="Enter your prompt for LLM..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              helperText="Tell the AI how to personalize WhatsApp messages for your recipients."
            />
          </Box>

          <TextField
            label="Sector"
            fullWidth
            value={sector}
            onChange={(e) => setSector(e.target.value)}
          />

          <TextField
            label="State"
            fullWidth
            value={state}
            onChange={(e) => setState(e.target.value)}
          />

          <Button
            type="submit"
            variant="contained"
            size="large"
            disabled={isLoading}
            sx={{ mt: 2 }}
          >
            {isLoading ? (
              <>
                <CircularProgress size={24} sx={{ mr: 1, color: 'white' }} />
                Sending...
              </>
            ) : (
              'Send WhatsApp Messages'
            )}
          </Button>

          {lastError && (
            <Alert severity="error" sx={{ mt: 2 }}>
              <Typography variant="body2">
                Error details: {lastError}
              </Typography>
              <Typography variant="body2">
                Make sure the backend server is running at <Link href={API_BASE_URL} target="_blank">{API_BASE_URL}</Link>
              </Typography>
            </Alert>
          )}
        </Box>
      </Paper>

      <Snackbar
        open={notification.open}
        autoHideDuration={6000}
        onClose={handleCloseNotification}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={handleCloseNotification} severity={notification.severity}>
          {notification.message}
        </Alert>
      </Snackbar>
    </Container>
  );
};

export default WhatsAppSender;

