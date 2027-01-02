import { useEffect, useState } from 'react'
import './Settings.css'

const ACCENT_COLORS = [
  { name: 'Blue', value: '#6366f1' },
  { name: 'Purple', value: '#8b5cf6' },
  { name: 'Green', value: '#10b981' },
  { name: 'Orange', value: '#f97316' },
  { name: 'Pink', value: '#ec4899' },
  { name: 'Cyan', value: '#06b6d4' },
]

const SECTIONS = [
  {
    id: 'general',
    label: 'General',
    icon: '⚙',
    description: 'Workspace information and general preferences.',
  },
  {
    id: 'appearance',
    label: 'Appearance',
    icon: '◐',
    description: 'Customize the visual appearance of your workspace.',
  },
  {
    id: 'profile',
    label: 'Profile',
    icon: '♙',
    description: 'View your account information.',
  },
  {
    id: 'ai',
    label: 'AI Assistant',
    icon: '✦',
    description: 'Information about your AI assistant.',
  },
  {
    id: 'gmail',
    label: 'Gmail',
    icon: '✉',
    description: 'Manage your Gmail integration.',
  },
  {
    id: 'notifications',
    label: 'Notifications',
    icon: '♧',
    description: 'Notification preferences and updates.',
  },
  {
    id: 'about',
    label: 'About',
    icon: 'ⓘ',
    description: 'Application information and version.',
  },
]

function Settings({ user }) {
  const [activeSection, setActiveSection] = useState('general')

  const [accentColor, setAccentColor] = useState(
    () => localStorage.getItem('pulse_accent_color') || '#6366f1',
  )

  useEffect(() => {
    document.documentElement.style.setProperty(
      '--accent-color',
      accentColor,
    )

    localStorage.setItem('pulse_accent_color', accentColor)
  }, [accentColor])

  const activeItem = SECTIONS.find(
    (section) => section.id === activeSection,
  )

  const renderContent = () => {
    switch (activeSection) {
      case 'general':
        return (
          <>
            <div className="settings-section-label">WORKSPACE</div>

            <div className="settings-content-card">
              <div className="settings-card-icon">▣</div>

              <div className="settings-card-content">
                <h3>Workspace information</h3>
                <p className="settings-card-value">Pulse Support</p>
                <span>
                  Your AI-powered customer support workspace.
                </span>
              </div>

              <span className="settings-status-badge">
                Active
              </span>
            </div>

            <div className="settings-detail-grid">
              <div className="settings-detail-card">
                <span>Platform</span>
                <strong>Pulse Support</strong>
              </div>

              <div className="settings-detail-card">
                <span>Environment</span>
                <strong>Development</strong>
              </div>
            </div>
          </>
        )

      case 'appearance':
        return (
          <>
            <div className="settings-section-label">
              PERSONALIZATION
            </div>

            <div className="settings-content-card">
              <div className="settings-card-icon">◐</div>

              <div className="settings-card-content">
                <h3>Accent color</h3>
                <p className="settings-card-value">
                  Customize your workspace
                </p>
                <span>
                  Choose a color for selected interface elements.
                </span>
              </div>
            </div>

            <div className="settings-color-card">
              <div className="settings-color-heading">
                <div>
                  <h3>Color palette</h3>
                  <p>Select your preferred accent color.</p>
                </div>

                <span
                  className="settings-current-color"
                  style={{ background: accentColor }}
                />
              </div>

              <div className="settings-color-options">
                {ACCENT_COLORS.map((color) => (
                  <button
                    key={color.value}
                    className={`settings-color-button ${
                      accentColor === color.value ? 'selected' : ''
                    }`}
                    style={{ '--swatch-color': color.value }}
                    onClick={() => setAccentColor(color.value)}
                    title={color.name}
                    aria-label={`Select ${color.name} accent color`}
                    aria-pressed={accentColor === color.value}
                  >
                    {accentColor === color.value ? '✓' : ''}
                  </button>
                ))}
              </div>

              <div className="settings-color-footer">
                <span>Selected color</span>
                <strong>{accentColor.toUpperCase()}</strong>
              </div>
            </div>
          </>
        )

      case 'profile':
        return (
          <>
            <div className="settings-section-label">
              ACCOUNT
            </div>

            <div className="settings-content-card">
              <div className="settings-profile-avatar">
                {(user?.name || user?.full_name || 'U')
                  .charAt(0)
                  .toUpperCase()}
              </div>

              <div className="settings-card-content">
                <h3>
                  {user?.name || user?.full_name || 'Your profile'}
                </h3>
                <p className="settings-card-value">
                  {user?.email || 'Email not available'}
                </p>
                <span>Account information</span>
              </div>
            </div>

            <div className="settings-info-note">
              Your account details are managed by the application
              authentication system.
            </div>
          </>
        )

      case 'ai':
        return (
          <>
            <div className="settings-section-label">
              AI CONFIGURATION
            </div>

            <div className="settings-content-card">
              <div className="settings-card-icon">✦</div>

              <div className="settings-card-content">
                <h3>Gemini AI</h3>
                <p className="settings-card-value">
                  AI assistant provider
                </p>
                <span>
                  Powers customer support conversations and AI
                  responses.
                </span>
              </div>

              <span className="settings-status-badge">
                Configured
              </span>
            </div>

            <div className="settings-info-note">
              Model selection and API configuration are managed
              securely by the backend.
            </div>
          </>
        )

      case 'gmail':
        return (
          <>
            <div className="settings-section-label">
              INTEGRATIONS
            </div>

            <div className="settings-content-card">
              <div className="settings-card-icon">✉</div>

              <div className="settings-card-content">
                <h3>Gmail integration</h3>
                <p className="settings-card-value">
                  Email connectivity
                </p>
                <span>
                  Connect and manage your Gmail account through
                  the Inbox page.
                </span>
              </div>

              <span className="settings-status-badge">
                Inbox
              </span>
            </div>

            <div className="settings-info-note">
              Gmail connection, permissions and email management
              are available in the Inbox section.
            </div>
          </>
        )

      case 'notifications':
        return (
          <>
            <div className="settings-section-label">
              PREFERENCES
            </div>

            <div className="settings-content-card">
              <div className="settings-card-icon">♧</div>

              <div className="settings-card-content">
                <h3>Notification preferences</h3>
                <p className="settings-card-value">
                  Notification management
                </p>
                <span>
                  Notification preferences are not available yet.
                </span>
              </div>

              <span className="settings-status-badge pending">
                Planned
              </span>
            </div>

            <div className="settings-info-note">
              Notification controls can be connected to the
              backend in a future update.
            </div>
          </>
        )

      case 'about':
        return (
          <>
            <div className="settings-section-label">
              APPLICATION
            </div>

            <div className="settings-content-card">
              <div className="settings-card-icon">✦</div>

              <div className="settings-card-content">
                <h3>Pulse Support</h3>
                <p className="settings-card-value">
                  AI Customer Support Platform
                </p>
                <span>
                  An intelligent workspace for managing customer
                  conversations.
                </span>
              </div>

              <span className="settings-status-badge">
                v1.0
              </span>
            </div>

            <div className="settings-detail-grid">
              <div className="settings-detail-card">
                <span>Application</span>
                <strong>Pulse Support</strong>
              </div>

              <div className="settings-detail-card">
                <span>Version</span>
                <strong>1.0</strong>
              </div>
            </div>
          </>
        )

      default:
        return null
    }
  }

  return (
    <div className="settings-page">
      <div className="settings-heading">
        <div>
          <div className="settings-eyebrow">
            WORKSPACE CONFIGURATION
          </div>

          <h1>Settings</h1>

          <p>
            Manage your workspace, personalize your experience
            and configure your integrations.
          </p>
        </div>
      </div>

      <div className="settings-layout">
        <aside className="settings-navigation">
          <div className="settings-navigation-heading">
            <span>SETTINGS MENU</span>
            <span className="settings-menu-count">07</span>
          </div>

          <div className="settings-navigation-list">
            {SECTIONS.map((section) => (
              <button
                key={section.id}
                className={`settings-nav-item ${
                  activeSection === section.id ? 'active' : ''
                }`}
                onClick={() => setActiveSection(section.id)}
                aria-current={
                  activeSection === section.id ? 'page' : undefined
                }
              >
                <span className="settings-nav-icon">
                  {section.icon}
                </span>

                <span className="settings-nav-label">
                  {section.label}
                </span>

                <span className="settings-nav-arrow">›</span>
              </button>
            ))}
          </div>

          <div className="settings-navigation-footer">
            <span className="settings-footer-indicator" />
            <div>
              <strong>Pulse Support</strong>
              <span>Workspace settings</span>
            </div>
          </div>
        </aside>

        <main className="settings-panel">
          <div className="settings-panel-heading">
            <div className="settings-panel-icon">
              {activeItem.icon}
            </div>

            <div>
              <h2>{activeItem.label}</h2>
              <p>{activeItem.description}</p>
            </div>
          </div>

          <div className="settings-panel-divider" />

          <div className="settings-panel-content">
            {renderContent()}
          </div>
        </main>
      </div>
    </div>
  )
}

export default Settings