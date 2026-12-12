import { NavLink } from "react-router-dom";

const links = [
  { to: "/products", label: "Products" },
  { to: "/chat", label: "Chatbot" },
  { to: "/about", label: "About" },
];

export default function NavBar() {
  return (
    <nav className="flex items-center gap-8 border-b border-gray-200 px-6 py-3">
      <span className="font-bold">BoxOps</span>
      <div className="flex gap-6">
        {links.map(({ to, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              isActive
                ? "font-medium text-blue-600"
                : "text-gray-600 hover:text-black"
            }
          >
            {label}
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
