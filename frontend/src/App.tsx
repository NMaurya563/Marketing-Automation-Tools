import React from 'react';
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import { Container, Nav, Navbar } from 'react-bootstrap';
import { ThemeProvider } from '@mui/material/styles';
import { createTheme } from '@mui/material';
import CssBaseline from '@mui/material/CssBaseline';
import { LocalizationProvider } from '@mui/x-date-pickers';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { Box, Card, CardContent, Typography, Grid, Button } from '@mui/material';
import EmailIcon from '@mui/icons-material/Email';
import SmsIcon from '@mui/icons-material/Sms';
import WhatsAppIcon from '@mui/icons-material/WhatsApp';
import TrackChangesIcon from '@mui/icons-material/TrackChanges';
import AutoGraphIcon from '@mui/icons-material/AutoGraph';
import EmailTracking from './components/email/EmailTracking';
import OpenStatus from './components/email/OpenStatus';
import EmailSender from './components/email/EmailSender';
import SMSSender from './components/sms/SMSSender';
import SMSRecords from './components/sms/SMSRecords';
import SMSTracking from './components/sms/SMSTracking';
import WhatsAppSender from './components/whatsapp/WhatsAppSender';
import WhatsAppRecords from './components/whatsapp/WhatsAppRecords';
import WhatsAppTracking from './components/whatsapp/WhatsAppTracking';
import 'bootstrap/dist/css/bootstrap.min.css';
import './App.css';

const theme = createTheme({
  palette: {
    primary: {
      main: '#2563eb',
      light: '#60a5fa',
      dark: '#1d4ed8'
    },
    secondary: {
      main: '#7c3aed',
      light: '#a78bfa',
      dark: '#5b21b6'
    },
    background: {
      default: '#f8fafc',
      paper: '#ffffff'
    }
  },
  typography: {
    h1: {
      fontSize: '2.5rem',
      fontWeight: 600,
      '@media (min-width:600px)': {
        fontSize: '3.5rem'
      }
    },
    h2: {
      fontSize: '2rem',
      fontWeight: 600,
      '@media (min-width:600px)': {
        fontSize: '2.5rem'
      }
    },
    h4: {
      fontWeight: 600
    },
    h5: {
      fontWeight: 500
    },
    body1: {
      fontSize: '1rem',
      lineHeight: 1.7
    }
  },
  components: {
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: '8px',
          textTransform: 'none',
          fontWeight: 500,
          padding: '8px 24px'
        },
        contained: {
          boxShadow: 'none',
          '&:hover': {
            boxShadow: '0px 4px 8px rgba(0, 0, 0, 0.1)'
          }
        }
      }
    },
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: '12px',
          boxShadow: '0px 4px 12px rgba(0, 0, 0, 0.05)'
        }
      }
    }
  }
});

const HomePage = () => (
  <Container className="mt-4">
    <Box sx={{ textAlign: 'center', mb: 8, mt: 4 }}>
      <Typography 
        variant="h1" 
        component="h1" 
        gutterBottom 
        className="gradient-text scalixity-brand"
        sx={{ 
          fontWeight: 800,
          letterSpacing: '-0.02em',
          mb: 3
        }}
      >
        NYS
      </Typography>
      <Typography 
        variant="h2" 
        component="h2" 
        gutterBottom 
        sx={{ 
          fontSize: { xs: '1.75rem', md: '2.25rem' },
          fontWeight: 600,
          color: 'text.primary',
          mb: 2
        }}
      >
        Marketing Model
      </Typography>
      <Typography 
        variant="h5" 
        color="text.secondary" 
        paragraph
        sx={{ 
          maxWidth: '800px',
          mx: 'auto',
          mb: 6
        }}
      >
        Elevate Your Marketing with AI-Powered Precision - Email, SMS & WhatsApp
      </Typography>
    </Box>

    <Typography variant="h4" gutterBottom sx={{ mb: 4, textAlign: 'center' }}>
      Marketing Channels
    </Typography>

    <Grid container spacing={4} sx={{ mb: 6 }}>
      {/* Email Section */}
      <Grid item xs={12} md={4}>
        <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column', transition: '0.3s', '&:hover': { transform: 'translateY(-5px)', boxShadow: 6 } }}>
          <CardContent sx={{ flexGrow: 1, textAlign: 'center' }}>
            <EmailIcon sx={{ fontSize: 60, color: 'primary.main', mb: 2 }} />
            <Typography variant="h5" component="h2" gutterBottom>
              Email Marketing
            </Typography>
            <Typography variant="body1" color="text.secondary" paragraph>
              Create personalized email campaigns powered by AI. Our system automatically generates tailored content for each recipient.
            </Typography>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, mt: 2 }}>
              <Button
                component={Link}
                to="/sender"
                variant="contained"
                color="primary"
                fullWidth
              >
                Send Emails
              </Button>
              <Button
                component={Link}
                to="/tracking"
                variant="outlined"
                color="primary"
                fullWidth
              >
                View Tracking
              </Button>
            </Box>
          </CardContent>
        </Card>
      </Grid>

      {/* SMS Section */}
      <Grid item xs={12} md={4}>
        <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column', transition: '0.3s', '&:hover': { transform: 'translateY(-5px)', boxShadow: 6 } }}>
          <CardContent sx={{ flexGrow: 1, textAlign: 'center' }}>
            <SmsIcon sx={{ fontSize: 60, color: 'success.main', mb: 2 }} />
            <Typography variant="h5" component="h2" gutterBottom>
              SMS Marketing
            </Typography>
            <Typography variant="body1" color="text.secondary" paragraph>
              Reach your audience instantly with AI-powered SMS campaigns. Send personalized messages with 2-second delays between sends.
            </Typography>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, mt: 2 }}>
              <Button
                component={Link}
                to="/sms-sender"
                variant="contained"
                color="success"
                fullWidth
              >
                Send SMS
              </Button>
              <Button
                component={Link}
                to="/sms-tracking"
                variant="outlined"
                color="success"
                fullWidth
              >
                View Tracking
              </Button>
            </Box>
          </CardContent>
        </Card>
      </Grid>

      {/* WhatsApp Section */}
      <Grid item xs={12} md={4}>
        <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column', transition: '0.3s', '&:hover': { transform: 'translateY(-5px)', boxShadow: 6 } }}>
          <CardContent sx={{ flexGrow: 1, textAlign: 'center' }}>
            <WhatsAppIcon sx={{ fontSize: 60, color: '#25D366', mb: 2 }} />
            <Typography variant="h5" component="h2" gutterBottom>
              WhatsApp Marketing
            </Typography>
            <Typography variant="body1" color="text.secondary" paragraph>
              Engage with your audience on WhatsApp. Send conversational, AI-generated messages with automated tracking and analytics.
            </Typography>
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, mt: 2 }}>
              <Button
                component={Link}
                to="/whatsapp-sender"
                variant="contained"
                sx={{ 
                  bgcolor: '#25D366',
                  '&:hover': { bgcolor: '#20BA5A' }
                }}
                fullWidth
              >
                Send WhatsApp
              </Button>
              <Button
                component={Link}
                to="/whatsapp-tracking"
                variant="outlined"
                sx={{ 
                  borderColor: '#25D366',
                  color: '#25D366',
                  '&:hover': { borderColor: '#20BA5A', bgcolor: 'rgba(37, 211, 102, 0.1)' }
                }}
                fullWidth
              >
                View Tracking
              </Button>
            </Box>
          </CardContent>
        </Card>
      </Grid>
    </Grid>

    <Typography variant="h4" gutterBottom sx={{ mb: 4, textAlign: 'center', mt: 4 }}>
      Analytics & Insights
    </Typography>

    <Grid container spacing={4}>
      <Grid item xs={12} md={4}>
        <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column', transition: '0.3s', '&:hover': { transform: 'translateY(-5px)', boxShadow: 6 } }}>
          <CardContent sx={{ flexGrow: 1, textAlign: 'center' }}>
            <TrackChangesIcon sx={{ fontSize: 60, color: 'primary.main', mb: 2 }} />
            <Typography variant="h5" component="h2" gutterBottom>
              Real-time Tracking
            </Typography>
            <Typography variant="body1" color="text.secondary" paragraph>
              Monitor all your campaign performance in real-time. Get detailed analytics and insights about delivery and engagement across all channels.
            </Typography>
            <Button
              component={Link}
              to="/tracking"
              variant="contained"
              color="primary"
              sx={{ mt: 2 }}
            >
              View Analytics
            </Button>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} md={4}>
        <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column', transition: '0.3s', '&:hover': { transform: 'translateY(-5px)', boxShadow: 6 } }}>
          <CardContent sx={{ flexGrow: 1, textAlign: 'center' }}>
            <AutoGraphIcon sx={{ fontSize: 60, color: 'primary.main', mb: 2 }} />
            <Typography variant="h5" component="h2" gutterBottom>
              Smart Scheduling
            </Typography>
            <Typography variant="body1" color="text.secondary" paragraph>
              Schedule your campaigns for optimal delivery times. Our AI helps you reach your audience when they're most likely to engage.
            </Typography>
            <Button
              component={Link}
              to="/sender"
              variant="contained"
              color="primary"
              sx={{ mt: 2 }}
            >
              Schedule Now
            </Button>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} md={4}>
        <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column', transition: '0.3s', '&:hover': { transform: 'translateY(-5px)', boxShadow: 6 } }}>
          <CardContent sx={{ flexGrow: 1, textAlign: 'center' }}>
            <EmailIcon sx={{ fontSize: 60, color: 'primary.main', mb: 2 }} />
            <Typography variant="h5" component="h2" gutterBottom>
              Open Status
            </Typography>
            <Typography variant="body1" color="text.secondary" paragraph>
              Track email opens and engagement rates. See who opened your emails and when for better campaign optimization.
            </Typography>
            <Button
              component={Link}
              to="/open-status"
              variant="contained"
              color="primary"
              sx={{ mt: 2 }}
            >
              View Status
            </Button>
          </CardContent>
        </Card>
      </Grid>
    </Grid>

    <Box sx={{ 
      mt: 8, 
      textAlign: 'center', 
      bgcolor: 'background.paper', 
      py: 6, 
      px: 4,
      borderRadius: 4,
      boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)'
    }}>
      <Typography variant="h4" gutterBottom className="gradient-text">
        Ready to Scale Your Marketing?
      </Typography>
      <Typography variant="body1" color="text.secondary" paragraph sx={{ maxWidth: '600px', mx: 'auto', mb: 4 }}>
        Join NYS's AI-powered platform and transform your marketing strategy across Email, SMS, and WhatsApp channels today.
      </Typography>
      <Button
        component={Link}
        to="/sender"
        variant="contained"
        color="primary"
        size="large"
        sx={{ 
          py: 1.5,
          px: 4,
          fontSize: '1.1rem'
        }}
      >
        Get Started Now
      </Button>
    </Box>
  </Container>
);

function App() {
  return (
    <BrowserRouter>
      <ThemeProvider theme={theme}>
        <LocalizationProvider dateAdapter={AdapterDateFns}>
          <CssBaseline />
          <Navbar bg="dark" variant="dark" expand="lg" className="scalixity-navbar">
            <Container>
              <Navbar.Brand as={Link} to="/" className="d-flex align-items-center">
                <Typography 
                  variant="h6" 
                  component="span" 
                  className="gradient-text"
                  sx={{ 
                    fontWeight: 800,
                    letterSpacing: '0.02em',
                    fontSize: '1.5rem'
                  }}
                >
                  NYS
                </Typography>
              </Navbar.Brand>
              <Navbar.Toggle aria-controls="basic-navbar-nav" />
              <Navbar.Collapse id="basic-navbar-nav">
                <Nav className="me-auto">
                  <Nav.Link as={Link} to="/">Home</Nav.Link>
                  <Nav.Link as={Link} to="/sender">Send Emails</Nav.Link>
                  <Nav.Link as={Link} to="/sms-sender">Send SMS</Nav.Link>
                  <Nav.Link as={Link} to="/whatsapp-sender">Send WhatsApp</Nav.Link>
                  <Nav.Link as={Link} to="/tracking">Email Tracking</Nav.Link>
                  <Nav.Link as={Link} to="/sms-tracking">SMS Tracking</Nav.Link>
                  <Nav.Link as={Link} to="/whatsapp-tracking">WhatsApp Tracking</Nav.Link>
                  <Nav.Link as={Link} to="/open-status">Open Status</Nav.Link>
                </Nav>
              </Navbar.Collapse>
            </Container>
          </Navbar>

          <Container>
            <Routes>
              <Route path="/sender" element={<EmailSender />} />
              <Route path="/sms-sender" element={<SMSSender />} />
              <Route path="/whatsapp-sender" element={<WhatsAppSender />} />
              <Route path="/tracking" element={<EmailTracking />} />
              <Route path="/sms-tracking" element={<SMSTracking />} />
              <Route path="/whatsapp-tracking" element={<WhatsAppTracking />} />
              <Route path="/sms-records" element={<SMSRecords />} />
              <Route path="/whatsapp-records" element={<WhatsAppRecords />} />
              <Route path="/open-status" element={<OpenStatus />} />
              <Route path="/" element={<HomePage />} />
            </Routes>
          </Container>
        </LocalizationProvider>
      </ThemeProvider>
    </BrowserRouter>
  );
}

export default App;
