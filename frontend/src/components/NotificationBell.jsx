import { useCallback, useEffect, useRef, useState } from "react";
import { Bell, Check, CheckCheck } from "lucide-react";
import client, { getErrorMessage } from "../services/client.js";
import { useAuth } from "./AuthContext.jsx";

export default function NotificationBell() {
  const { isUser } = useAuth();
  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const ref = useRef(null);

  const refresh = useCallback(async () => {
    if (!isUser) return;

    try {
      const [notificationResponse, countResponse] = await Promise.all([
        client.get("/notifications"),
        client.get("/notifications/unread-count"),
      ]);

      setNotifications(notificationResponse.data);
      setUnreadCount(countResponse.data.unread_count);
      setError("");
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [isUser]);

  useEffect(() => {
    if (!isUser) {
      setNotifications([]);
      setUnreadCount(0);
      return;
    }

    refresh();
    const interval = window.setInterval(refresh, 30000);
    return () => window.clearInterval(interval);
  }, [isUser, refresh]);

  useEffect(() => {
    const close = (event) => {
      if (ref.current && !ref.current.contains(event.target)) {
        setOpen(false);
      }
    };

    const escape = (event) => {
      if (event.key === "Escape") setOpen(false);
    };

    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", escape);

    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", escape);
    };
  }, []);

  const markRead = async (id) => {
    setLoading(true);
    try {
      await client.patch(`/notifications/${id}/read`);
      await refresh();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const markAllRead = async () => {
    setLoading(true);
    try {
      await client.patch("/notifications/read-all");
      await refresh();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  if (!isUser) return null;

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => {
          setOpen((value) => !value);
          refresh();
        }}
        aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ""}`}
        aria-expanded={open}
        className="relative rounded-full p-2 text-charcoal hover:bg-tint"
      >
        <Bell className="h-5 w-5" />
        {unreadCount > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-xs font-bold text-white">
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Notifications"
          className="card absolute right-0 z-50 mt-2 w-80 max-w-[calc(100vw-2rem)] p-3 shadow-lg sm:w-96"
        >
          <div className="flex items-center justify-between border-b border-line pb-3">
            <div>
              <h2 className="font-bold text-ink">Notifications</h2>
              <p className="text-xs text-sage">
                {unreadCount} unread
              </p>
            </div>

            <button
              type="button"
              onClick={markAllRead}
              disabled={loading || unreadCount === 0}
              className="flex items-center gap-1 text-xs font-semibold text-deep hover:underline disabled:opacity-40"
            >
              <CheckCheck className="h-4 w-4" />
              Mark all read
            </button>
          </div>

          {error && (
            <p role="alert" className="py-3 text-sm text-red-600">
              {error}
            </p>
          )}

          <div className="max-h-96 overflow-y-auto">
            {notifications.length === 0 ? (
              <p className="py-8 text-center text-sm text-sage">
                No notifications yet.
              </p>
            ) : (
              notifications.map((notification) => (
                <div
                  key={notification.id}
                  className={`border-b border-line py-3 last:border-0 ${
                    notification.is_read ? "opacity-70" : "bg-tint/50"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="text-sm font-bold text-ink">
                        {notification.title}
                      </p>
                      <p className="mt-1 text-sm text-charcoal">
                        {notification.message}
                      </p>
                      <p className="mt-1 text-xs text-sage">
                        {new Date(notification.created_at).toLocaleString()}
                      </p>
                    </div>

                    {!notification.is_read && (
                      <button
                        type="button"
                        onClick={() => markRead(notification.id)}
                        disabled={loading}
                        aria-label="Mark notification as read"
                        title="Mark as read"
                        className="shrink-0 rounded-lg p-2 text-deep hover:bg-tint disabled:opacity-40"
                      >
                        <Check className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
