import './App.css'

const conversations = [
  {
    initials: 'JD',
    name: 'John Davis',
    email: 'john.davis@example.com',
    subject: 'Order delivery problem',
    message: 'My order has not arrived yet...',
    time: '2 min ago',
    status: 'Open',
    color: 'purple',
  },
  {
    initials: 'SM',
    name: 'Sarah Miller',
    email: 'sarah.m@example.com',
    subject: 'Refund request',
    message: 'I would like to request a refund...',
    time: '15 min ago',
    status: 'Pending',
    color: 'blue',
  },
  {
    initials: 'RJ',
    name: 'Robert Johnson',
    email: 'robert.j@example.com',
    subject: 'Account access issue',
    message: 'I cannot access my account...',
    time: '32 min ago',
    status: 'Resolved',
    color: 'orange',
  },
  {
    initials: 'EW',
    name: 'Emily Wilson',
    email: 'emily.w@example.com',
    subject: 'Payment confirmation',
    message: 'I have completed my payment...',
    time: '1 hour ago',
    status: 'Open',
    color: 'pink',
  },
  {
    initials: 'MK',
    name: 'Michael King',
    email: 'michael.k@example.com',
    subject: 'Product information',
    message: 'Could you tell me more about...',
    time: '2 hours ago',
    status: 'Resolved',
    color: 'green',
  },
]

const stats = [
  {
    label: 'Total conversations',
    value: '2,548',
    change: '+12.8%',
    note: 'vs. last month',
    icon: 'chat',
    color: 'purple',
  },
  {
    label: 'Open conversations',
    value: '128',
    change: '+8.2%',
    note: 'vs. last month',
    icon: 'inbox',
    color: 'blue',
  },
  {
    label: 'Resolved today',
    value: '86',
    change: '+18.4%',
    note: 'vs. yesterday',
    icon: 'check',
    color: 'green',
  },
  {
    label: 'Average response',
    value: '1.8m',
    change: '-12.5%',
    note: 'vs. last month',
    icon: 'clock',
    color: 'orange',
  },
]

function Icon({ name, size = 20 }) {
  const paths = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /></>,
    chat: <><path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8A8.5 8.5 0 0 1 8.7 3.9a8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z" /></>,
    inbox: <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 13h5l2 3h4l2-3h5" /></>,
    users: <><path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" /><circle cx="10" cy="7" r="4" /><path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></>,
    bot: <><rect x="3" y="7" width="18" height="14" rx="3" /><path d="M12 3v4M8 13h.01M16 13h.01M9 17h6" /></>,
    chart: <><path d="M3 3v18h18" /><path d="m19 9-5 5-4-4-5 5" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.6-1.4-2.4 1.4-1.1a8 8 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.6a8 8 0 0 1 1.7-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.6 1.4 2.4-1.4 1.1a8 8 0 0 1 0 2Z" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    check: <><path d="m5 12 4 4L19 6" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    more: <><circle cx="5" cy="12" r="1" /><circle cx="12" cy="12" r="1" /><circle cx="19" cy="12" r="1" /></>,
  }

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  )
}

function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">
          <span>✦</span>
        </div>
        <span>pulse<span className="brand-light">support</span></span>
      </div>

      <div className="workspace">
        <div className="workspace-avatar">P</div>
        <div className="workspace-info">
          <strong>Pulse Workspace</strong>
          <span>Free plan</span>
        </div>
        <span className="workspace-arrow">⌄</span>
      </div>

      <div className="nav-section">
        <span className="nav-label">WORKSPACE</span>

        <a href="#dashboard" className="nav-item active">
          <Icon name="grid" />
          <span>Dashboard</span>
        </a>

        <a href="#conversations" className="nav-item">
          <Icon name="chat" />
          <span>Conversations</span>
          <span className="nav-count">12</span>
        </a>

        <a href="#inbox" className="nav-item">
          <Icon name="inbox" />
          <span>Inbox</span>
        </a>

        <a href="#customers" className="nav-item">
          <Icon name="users" />
          <span>Customers</span>
        </a>
      </div>

      <div className="nav-section">
        <span className="nav-label">INTELLIGENCE</span>

        <a href="#ai-assistant" className="nav-item">
          <Icon name="bot" />
          <span>AI Assistant</span>
          <span className="ai-badge">AI</span>
        </a>

        <a href="#analytics" className="nav-item">
          <Icon name="chart" />
          <span>Analytics</span>
        </a>
      </div>

      <div className="sidebar-bottom">
        <a href="#settings" className="nav-item">
          <Icon name="settings" />
          <span>Settings</span>
        </a>

        <div className="sidebar-divider" />

        <div className="profile">
          <div className="profile-avatar">E</div>
          <div className="profile-info">
            <strong>Workspace Admin</strong>
            <span>Administrator</span>
          </div>
          <Icon name="more" size={18} />
        </div>
      </div>
    </aside>
  )
}

function StatCard({ stat }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span className="stat-label">{stat.label}</span>
        <div className={`stat-icon ${stat.color}`}>
          <Icon name={stat.icon} size={19} />
        </div>
      </div>

      <div className="stat-value">{stat.value}</div>

      <div className="stat-footer">
        <span className="stat-change">{stat.change}</span>
        <span className="stat-note">{stat.note}</span>
      </div>
    </div>
  )
}

function ActivityChart() {
  const bars = [
    35, 52, 42, 65, 48, 72, 55,
    40, 60, 76, 50, 67, 45, 82,
    60, 48, 70, 88, 55, 74, 63,
    45, 68, 90, 58, 76, 65, 95,
  ]

  return (
    <div className="chart-card">
      <div className="card-heading">
        <div>
          <h3>Conversation activity</h3>
          <p>Track your customer support performance</p>
        </div>

        <button className="period-button">
          Last 30 days <span>⌄</span>
        </button>
      </div>

      <div className="chart-summary">
        <strong>1,284</strong>
        <span className="chart-growth">↗ 14.2%</span>
        <span className="chart-comparison">vs. previous period</span>
      </div>

      <div className="chart">
        <div className="chart-y-axis">
          <span>100</span>
          <span>75</span>
          <span>50</span>
          <span>25</span>
          <span>0</span>
        </div>

        <div className="chart-main">
          <div className="chart-grid">
            {[1, 2, 3, 4, 5].map((line) => (
              <div key={line} />
            ))}
          </div>

          <div className="chart-bars">
            {bars.map((height, index) => (
              <div
                key={index}
                className="chart-bar"
                style={{ height: `${height}%` }}
              />
            ))}
          </div>

          <div className="chart-x-axis">
            <span>Nov 15</span>
            <span>Nov 22</span>
            <span>Nov 29</span>
            <span>Dec 06</span>
            <span>Dec 14</span>
          </div>
        </div>
      </div>
    </div>
  )
}

function RecentConversations() {
  return (
    <div className="conversations-card" id="conversations">
      <div className="card-heading">
        <div>
          <h3>Recent conversations</h3>
          <p>Keep track of your latest customer requests</p>
        </div>

        <a href="#conversations" className="view-all">
          View all <Icon name="arrow" size={15} />
        </a>
      </div>

      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>CUSTOMER</th>
              <th>SUBJECT</th>
              <th>STATUS</th>
              <th>TIME</th>
              <th></th>
            </tr>
          </thead>

          <tbody>
            {conversations.map((conversation) => (
              <tr key={conversation.email}>
                <td>
                  <div className="customer-cell">
                    <div className={`customer-avatar ${conversation.color}`}>
                      {conversation.initials}
                    </div>
                    <div>
                      <strong>{conversation.name}</strong>
                      <span>{conversation.email}</span>
                    </div>
                  </div>
                </td>

                <td>
                  <div className="subject-cell">
                    <strong>{conversation.subject}</strong>
                    <span>{conversation.message}</span>
                  </div>
                </td>

                <td>
                  <span className={`status ${conversation.status.toLowerCase()}`}>
                    <span className="status-dot" />
                    {conversation.status}
                  </span>
                </td>

                <td className="time-cell">{conversation.time}</td>

                <td>
                  <button className="more-button" aria-label="More options">
                    <Icon name="more" size={19} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function App() {
  return (
    <div className="app-layout">
      <Sidebar />

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-divider">/</span>
            <strong>Dashboard</strong>
          </div>

          <div className="topbar-actions">
            <button className="search-button">
              <Icon name="search" size={18} />
              <span>Search anything...</span>
              <kbd>⌘ K</kbd>
            </button>

            <button className="notification-button" aria-label="Notifications">
              <Icon name="bell" size={19} />
              <span />
            </button>

            <div className="topbar-avatar">E</div>
          </div>
        </header>

        <div className="dashboard-content" id="dashboard">
          <section className="welcome-section">
            <div>
              <div className="welcome-date">MONDAY, DECEMBER 14, 2026</div>
              <h1>Good evening, Admin <span>✦</span></h1>
              <p>Here's what's happening with your support team today.</p>
            </div>

            <button className="new-conversation">
              <span>+</span> New conversation
            </button>
          </section>

          <section className="stats-grid">
            {stats.map((stat) => (
              <StatCard key={stat.label} stat={stat} />
            ))}
          </section>

          <section className="overview-grid">
            <ActivityChart />

            <div className="performance-card">
              <div className="card-heading">
                <div>
                  <h3>AI performance</h3>
                  <p>Your assistant overview</p>
                </div>
                <div className="ai-status">
                  <span /> Active
                </div>
              </div>

              <div className="performance-score">
                <div className="score-circle">
                  <div>
                    <strong>94%</strong>
                    <span>Efficiency</span>
                  </div>
                </div>
              </div>

              <div className="performance-metrics">
                <div>
                  <span className="metric-dot purple-dot" />
                  <span>AI resolved</span>
                  <strong>76%</strong>
                </div>
                <div>
                  <span className="metric-dot blue-dot" />
                  <span>Human assisted</span>
                  <strong>24%</strong>
                </div>
              </div>

              <div className="performance-footer">
                <Icon name="check" size={16} />
                AI assistant is performing well
              </div>
            </div>
          </section>

          <section className="recent-section">
            <RecentConversations />
          </section>

          <footer className="dashboard-footer">
            <span>© 2026 Pulse Support</span>
            <span>Built for better customer experiences.</span>
          </footer>
        </div>
      </main>
    </div>
  )
}

export default App