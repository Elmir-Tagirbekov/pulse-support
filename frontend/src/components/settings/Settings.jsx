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

  const sections = [
    { id: 'general', label: 'General', icon: '⚙' },
    { id: 'appearance', label: 'Appearance', icon: '◐' },
    { id: 'profile', label: 'Profile', icon: '♙' },
    { id: 'ai', label: 'AI Assistant', icon: '✦' },
    { id: 'gmail', label: 'Gmail', icon: '✉' },
    { id: 'notifications', label: 'Notifications', icon: '♧' },
    { id: 'about', label: 'About', icon: 'ⓘ' },
  ]

  return (
    <div className="settings-page">
      <div className="settings-heading">
        <div>
          <h1>Settings</h1>
          <p>Manage your workspace preferences and configuration.</p>
        </div>
      </div>

      <div className="settings-layout">
        <aside className="settings-navigation">
          {sections.map((section) => (
            <button
              key={section.id}
              className={`settings-nav-item ${
                activeSection === section.id ? 'active' : ''
              }`}
              onClick={() => setActiveSection(section.id)}
            >
              <span className="settings-nav-icon">{section.icon}</span>
              <span>{section.label}</span>
            </button>
          ))}
        </aside>

        <main className="settings-panel">
          {activeSection === 'general' && (
            <section>
              <h2>General</h2>
              <p className="settings-description">
                General workspace preferences.
              </p>

              <div className="settings-info-card">
                <h3>Workspace</h3>
                <p>Pulse Support</p>
                <span>AI-powered customer support workspace</span>
              </div>
            </section>
          )}

          {activeSection === 'appearance' && (
            <section>
              <h2>Appearance</h2>
              <p className="settings-description">
                Customize the appearance of your workspace.
              </p>

              <div className="settings-option">
                <div>
                  <h3>Accent color</h3>
                  <p>Choose your preferred interface accent color.</p>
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
                    >
                      {accentColor === color.value ? '✓' : ''}
                    </button>
                  ))}
                </div>
              </div>
            </section>
          )}

          {activeSection === 'profile' && (
            <section>
              <h2>Profile</h2>
              <p className="settings-description">
                Your account information.
              </p>

              <div className="settings-info-card">
                <h3>{user?.name || user?.full_name || 'Your profile'}</h3>
                <p>{user?.email || 'Email not available'}</p>
                <span>Account information</span>
              </div>
            </section>
          )}

          {activeSection === 'ai' && (
            <section>
              <h2>AI Assistant</h2>
              <p className="settings-description">
                AI assistant configuration.
              </p>

              <div className="settings-info-card">
                <h3>Gemini AI</h3>
                <p>AI assistant provider</p>
                <span>
                  Model configuration is managed by the backend.
                </span>
              </div>
            </section>
          )}

          {activeSection === 'gmail' && (
            <section>
              <h2>Gmail</h2>
              <p className="settings-description">
                Gmail integration information.
              </p>

              <div className="settings-info-card">
                <h3>Gmail Integration</h3>
                <p>Manage your Gmail connection from the Inbox page.</p>
                <span>
                  Connection and permissions are managed separately.
                </span>
              </div>
            </section>
          )}

          {activeSection === 'notifications' && (
            <section>
              <h2>Notifications</h2>
              <p className="settings-description">
                Notification preferences.
              </p>

              <div className="settings-info-card">
                <h3>Notifications</h3>
                <p>Notification preferences are not configured yet.</p>
                <span>This section will be connected to the backend.</span>
              </div>
            </section>
          )}

          {activeSection === 'about' && (
            <section>
              <h2>About</h2>
              <p className="settings-description">
                Information about Pulse Support.
              </p>

              <div className="settings-info-card">
                <h3>Pulse Support</h3>
                <p>AI Customer Support Platform</p>
                <span>Version 1.0</span>
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  )
}

export default Settings