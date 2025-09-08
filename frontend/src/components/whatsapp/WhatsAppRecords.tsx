import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { API_ENDPOINTS } from '../../config';
import {
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  TextField,
  Typography,
  Box,
} from '@mui/material';

interface WhatsAppRecord {
  id: number;
  recipient_phone: string;
  company_name: string | null;
  contact_person: string | null;
  sector: string | null;
  state: string | null;
  sent_at: string;
  success: boolean;
  error_message: string | null;
  message_content: string | null;
}

interface WhatsAppRecordFilters {
  start_date?: string;
  end_date?: string;
  sector?: string;
  state?: string;
}

const WhatsAppRecords: React.FC = () => {
  const [records, setRecords] = useState<WhatsAppRecord[]>([]);
  const [filters, setFilters] = useState<WhatsAppRecordFilters>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchRecords = async () => {
      try {
        setLoading(true);
        const params = new URLSearchParams();
        if (filters.start_date) params.append('start_date', filters.start_date);
        if (filters.end_date) params.append('end_date', filters.end_date);
        if (filters.sector) params.append('sector', filters.sector);
        if (filters.state) params.append('state', filters.state);
        
        const response = await axios.get(`${API_ENDPOINTS.WHATSAPP_RECORDS}?${params.toString()}`);
        setRecords(response.data);
        setError(null);
      } catch (err) {
        setError('Failed to fetch WhatsApp records');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchRecords();
  }, [filters]);

  const handleDateChange = (field: 'start_date' | 'end_date') => (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    setFilters(prev => ({
      ...prev,
      [field]: event.target.value || undefined
    }));
  };

  const handleFilterChange = (field: keyof WhatsAppRecordFilters) => (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    setFilters(prev => ({
      ...prev,
      [field]: event.target.value || undefined
    }));
  };

  if (loading) return <Typography>Loading...</Typography>;
  if (error) return <Typography color="error">{error}</Typography>;

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        WhatsApp Records
      </Typography>

      <Box sx={{ mb: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
        <TextField
          label="Start Date"
          type="date"
          value={filters.start_date || ''}
          onChange={handleDateChange('start_date')}
          InputLabelProps={{ shrink: true }}
        />
        <TextField
          label="End Date"
          type="date"
          value={filters.end_date || ''}
          onChange={handleDateChange('end_date')}
          InputLabelProps={{ shrink: true }}
        />
        <TextField
          label="Sector"
          value={filters.sector || ''}
          onChange={handleFilterChange('sector')}
        />
        <TextField
          label="State"
          value={filters.state || ''}
          onChange={handleFilterChange('state')}
        />
      </Box>

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell>ID</TableCell>
              <TableCell>Phone</TableCell>
              <TableCell>Contact Person</TableCell>
              <TableCell>Company</TableCell>
              <TableCell>Sector</TableCell>
              <TableCell>State</TableCell>
              <TableCell>Sent At</TableCell>
              <TableCell>Status</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {records.map((record) => (
              <TableRow key={record.id}>
                <TableCell>{record.id}</TableCell>
                <TableCell>{record.recipient_phone}</TableCell>
                <TableCell>{record.contact_person || '-'}</TableCell>
                <TableCell>{record.company_name || '-'}</TableCell>
                <TableCell>{record.sector || '-'}</TableCell>
                <TableCell>{record.state || '-'}</TableCell>
                <TableCell>{record.sent_at}</TableCell>
                <TableCell>
                  {record.success ? (
                    <Typography color="success.main">Success</Typography>
                  ) : (
                    <Typography color="error.main">Failed</Typography>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  );
};

export default WhatsAppRecords;

