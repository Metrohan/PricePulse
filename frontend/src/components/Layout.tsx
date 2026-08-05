import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import styles from './Layout.module.css'

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <div className={styles.shell}>
      <nav className={styles.nav}>
        <span className={styles.brand}>Deal Tracker</span>
        <div className={styles.links}>
          <NavLink to="/dashboard" className={({ isActive }) => isActive ? styles.active : ''}>
            Panel
          </NavLink>
          <NavLink to="/products" className={({ isActive }) => isActive ? styles.active : ''}>
            Ürünlerim
          </NavLink>
          <NavLink to="/matches" className={({ isActive }) => isActive ? styles.active : ''}>
            Eşleşmeler
          </NavLink>
          {user?.role === 'admin' && (
            <NavLink to="/admin/channels" className={({ isActive }) => isActive ? styles.active : ''}>
              Kanallar
            </NavLink>
          )}
          <NavLink to="/me" className={({ isActive }) => isActive ? styles.active : ''}>
            Hesabım
          </NavLink>
        </div>
        <button onClick={handleLogout} className={styles.logoutBtn}>
          Çıkış
        </button>
      </nav>
      <main className={styles.main}>
        <Outlet />
      </main>
    </div>
  )
}
