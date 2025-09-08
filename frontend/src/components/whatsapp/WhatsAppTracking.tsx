import React, { useEffect, useState, useCallback } from 'react';
import { Table, Container, Form, Button, Row, Col, Card, Badge, Dropdown, Spinner, Alert } from 'react-bootstrap';
import { 
  BsFilter,
  BsDownload,
  BsEnvelope,
  BsCheckCircleFill,
  BsXCircleFill,
  BsClockHistory
} from 'react-icons/bs';
import type { IconType, IconBaseProps } from 'react-icons';
import { Line, Pie, Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  BarElement,
  Filler,
} from 'chart.js';
import { API_ENDPOINTS } from '../../config';
import axios from 'axios';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  BarElement,
  Filler
);

interface WhatsAppRecord {
  id: number;
  sent_at: string;
  company_name: string;
  contact_person: string;
  recipient_phone: string;
  mobile_number: string | null;
  profile: string | null;
  sector: string;
  state: string;
  success: boolean;
  error_message?: string;
  message_content?: string;
}

interface DashboardStats {
  totalWhatsApp: number;
  successRate: number;
  failedWhatsApp: number;
  whatsappBySector: Record<string, number>;
  whatsappByState: Record<string, number>;
  dailyStats: {
    date: string;
    success: number;
    failed: number;
  }[];
}

interface WhatsAppRecordFilters {
  start_date: string;
  end_date: string;
  sector: string;
  state: string;
}

const WhatsAppTracking: React.FC = () => {
  const [records, setRecords] = useState<WhatsAppRecord[]>([]);
  const [filters, setFilters] = useState<WhatsAppRecordFilters>({
    start_date: new Date(new Date().setDate(new Date().getDate() - 7)).toISOString().split('T')[0],
    end_date: new Date().toISOString().split('T')[0],
    sector: '',
    state: ''
  });
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [stats, setStats] = useState<DashboardStats>({
    totalWhatsApp: 0,
    successRate: 0,
    failedWhatsApp: 0,
    whatsappBySector: {},
    whatsappByState: {},
    dailyStats: [],
  });

  const calculateStats = useCallback((records: WhatsAppRecord[]) => {
    try {
      const totalWhatsApp = records.length;
      const successfulWhatsApp = records.filter(r => r.success).length;
      const failedWhatsApp = totalWhatsApp - successfulWhatsApp;
      const successRate = totalWhatsApp > 0 ? (successfulWhatsApp / totalWhatsApp) * 100 : 0;

      const whatsappBySector = records.reduce((acc, record) => {
        const sector = record.sector || 'Unknown';
        acc[sector] = (acc[sector] || 0) + 1;
        return acc;
      }, {} as Record<string, number>);

      const whatsappByState = records.reduce((acc, record) => {
        const state = record.state || 'Unknown';
        acc[state] = (acc[state] || 0) + 1;
        return acc;
      }, {} as Record<string, number>);

      const dailyStats = records.reduce((acc, record) => {
        const date = new Date(record.sent_at).toISOString().split('T')[0];
        if (!acc[date]) {
          acc[date] = { success: 0, failed: 0 };
        }
        if (record.success) {
          acc[date].success++;
        } else {
          acc[date].failed++;
        }
        return acc;
      }, {} as Record<string, { success: number; failed: number }>);

      const formattedDailyStats = Object.entries(dailyStats)
        .map(([date, stats]) => ({
          date,
          ...stats,
        }))
        .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());

      setStats({
        totalWhatsApp,
        successRate,
        failedWhatsApp,
        whatsappBySector,
        whatsappByState,
        dailyStats: formattedDailyStats,
      });
    } catch (error) {
      console.error('Error calculating stats:', error);
      setError('Error calculating statistics from WhatsApp records');
    }
  }, []);

  const loadWhatsAppRecords = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      let url = `${API_ENDPOINTS.WHATSAPP_RECORDS}`;
      const params = new URLSearchParams();
      
      if (filters.start_date) params.append('start_date', filters.start_date);
      if (filters.end_date) params.append('end_date', filters.end_date);
      if (filters.sector) params.append('sector', filters.sector);
      if (filters.state) params.append('state', filters.state);
      
      if (params.toString()) {
        url += `?${params.toString()}`;
      }
      
      const response = await axios.get(url);
      
      if (!Array.isArray(response.data)) {
        throw new Error('Invalid response format: expected an array of records');
      }
      
      setRecords(response.data);
      calculateStats(response.data);
    } catch (error) {
      console.error('Error loading WhatsApp records:', error);
      setError('Failed to load WhatsApp records. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }, [filters, calculateStats]);

  useEffect(() => {
    loadWhatsAppRecords();
  }, [loadWhatsAppRecords]);

  const handleFilterChange = (field: keyof WhatsAppRecordFilters, value: string) => {
    setFilters(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const renderIcon = useCallback((Icon: IconType, props: IconBaseProps) => {
    const Component = Icon as React.ComponentType<IconBaseProps>;
    return <Component {...props} />;
  }, []);

  const downloadCSV = () => {
    const headers = ['ID', 'Phone', 'Contact Person', 'Company', 'Sector', 'State', 'Sent At', 'Status'];
    const csvContent = [
      headers.join(','),
      ...records.map(r => [
        r.id,
        r.recipient_phone,
        r.contact_person || '',
        r.company_name || '',
        r.sector || '',
        r.state || '',
        r.sent_at,
        r.success ? 'Success' : 'Failed'
      ].join(','))
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `whatsapp_records_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const dailyChartData = {
    labels: stats.dailyStats.map(s => new Date(s.date).toLocaleDateString()),
    datasets: [
      {
        label: 'Successful',
        data: stats.dailyStats.map(s => s.success),
        borderColor: 'rgb(75, 192, 192)',
        backgroundColor: 'rgba(75, 192, 192, 0.2)',
        fill: true,
      },
      {
        label: 'Failed',
        data: stats.dailyStats.map(s => s.failed),
        borderColor: 'rgb(255, 99, 132)',
        backgroundColor: 'rgba(255, 99, 132, 0.2)',
        fill: true,
      },
    ],
  };

  const sectorChartData = {
    labels: Object.keys(stats.whatsappBySector),
    datasets: [
      {
        label: 'WhatsApp by Sector',
        data: Object.values(stats.whatsappBySector),
        backgroundColor: [
          'rgba(255, 99, 132, 0.6)',
          'rgba(54, 162, 235, 0.6)',
          'rgba(255, 206, 86, 0.6)',
          'rgba(75, 192, 192, 0.6)',
          'rgba(153, 102, 255, 0.6)',
        ],
      },
    ],
  };

  const stateChartData = {
    labels: Object.keys(stats.whatsappByState).slice(0, 10),
    datasets: [
      {
        label: 'WhatsApp by State',
        data: Object.values(stats.whatsappByState).slice(0, 10),
        backgroundColor: 'rgba(54, 162, 235, 0.6)',
      },
    ],
  };

  return (
    <Container fluid className="mt-4">
      <Row className="mb-4">
        <Col>
          <h2 className="mb-0">WhatsApp Campaign Tracking</h2>
          <p className="text-muted">Monitor your WhatsApp campaign performance</p>
        </Col>
      </Row>

      {error && (
        <Alert variant="danger" className="mb-4">
          {error}
        </Alert>
      )}

      <Card className="mb-4">
        <Card.Body>
          <Row className="mb-3">
            <Col md={3}>
              <Form.Group>
                <Form.Label>Start Date</Form.Label>
                <Form.Control
                  type="date"
                  value={filters.start_date}
                  onChange={(e) => handleFilterChange('start_date', e.target.value)}
                />
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group>
                <Form.Label>End Date</Form.Label>
                <Form.Control
                  type="date"
                  value={filters.end_date}
                  onChange={(e) => handleFilterChange('end_date', e.target.value)}
                />
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group>
                <Form.Label>Sector</Form.Label>
                <Form.Control
                  type="text"
                  placeholder="Filter by sector"
                  value={filters.sector}
                  onChange={(e) => handleFilterChange('sector', e.target.value)}
                />
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group>
                <Form.Label>State</Form.Label>
                <Form.Control
                  type="text"
                  placeholder="Filter by state"
                  value={filters.state}
                  onChange={(e) => handleFilterChange('state', e.target.value)}
                />
              </Form.Group>
            </Col>
          </Row>
        </Card.Body>
      </Card>

      <Row className="mb-4">
        <Col md={3}>
          <Card className="text-center">
            <Card.Body>
              {renderIcon(BsEnvelope, { size: 30, className: "text-primary mb-2" })}
              <h3>{stats.totalWhatsApp}</h3>
              <p className="text-muted mb-0">Total WhatsApp</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="text-center">
            <Card.Body>
              {renderIcon(BsCheckCircleFill, { size: 30, className: "text-success mb-2" })}
              <h3>{stats.successRate.toFixed(1)}%</h3>
              <p className="text-muted mb-0">Success Rate</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="text-center">
            <Card.Body>
              {renderIcon(BsXCircleFill, { size: 30, className: "text-danger mb-2" })}
              <h3>{stats.failedWhatsApp}</h3>
              <p className="text-muted mb-0">Failed WhatsApp</p>
            </Card.Body>
          </Card>
        </Col>
        <Col md={3}>
          <Card className="text-center">
            <Card.Body>
              {renderIcon(BsClockHistory, { size: 30, className: "text-info mb-2" })}
              <h3>{stats.dailyStats.length}</h3>
              <p className="text-muted mb-0">Days Tracked</p>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row className="mb-4">
        <Col md={6}>
          <Card>
            <Card.Header>
              <h5>Daily WhatsApp Statistics</h5>
            </Card.Header>
            <Card.Body>
              <Line data={dailyChartData} options={{ responsive: true }} />
            </Card.Body>
          </Card>
        </Col>
        <Col md={6}>
          <Card>
            <Card.Header>
              <h5>WhatsApp by Sector</h5>
            </Card.Header>
            <Card.Body>
              <Pie data={sectorChartData} options={{ responsive: true }} />
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <Row className="mb-4">
        <Col>
          <Card>
            <Card.Header className="d-flex justify-content-between align-items-center">
              <h5>WhatsApp Records</h5>
              <Button variant="primary" size="sm" onClick={downloadCSV}>
                {renderIcon(BsDownload, { className: "me-2" })}
                Download CSV
              </Button>
            </Card.Header>
            <Card.Body>
              {isLoading ? (
                <div className="text-center py-5">
                  <Spinner animation="border" role="status">
                    <span className="visually-hidden">Loading...</span>
                  </Spinner>
                </div>
              ) : (
                <Table striped bordered hover responsive>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Phone</th>
                      <th>Contact Person</th>
                      <th>Company</th>
                      <th>Sector</th>
                      <th>State</th>
                      <th>Sent At</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {records.map((record) => (
                      <tr key={record.id}>
                        <td>{record.id}</td>
                        <td>{record.recipient_phone}</td>
                        <td>{record.contact_person || '-'}</td>
                        <td>{record.company_name || '-'}</td>
                        <td>{record.sector || '-'}</td>
                        <td>{record.state || '-'}</td>
                        <td>{new Date(record.sent_at).toLocaleString()}</td>
                        <td>
                          {record.success ? (
                            <Badge bg="success">Success</Badge>
                          ) : (
                            <Badge bg="danger">Failed</Badge>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default WhatsAppTracking;

