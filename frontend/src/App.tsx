import "./App.css";

import {
  createBrowserRouter,
  Navigate,
  RouterProvider,
} from "react-router-dom";

import RootLayout from "./layouts/RootLayout";
import ProductsPage from "./pages/Products";
import ChatPage from "./pages/Chat";
import AboutPage from "./pages/About";
import ProductServices from "./services/productService";

const router = createBrowserRouter([
  {
    path: "/",
    element: <RootLayout />,
    children: [
      { index: true, element: <Navigate to="/products" replace /> },
      {
        path: "products",
        element: <ProductsPage />,
        loader: () => ProductServices.getAll(),
      },
      { path: "chat", element: <ChatPage /> },
      { path: "about", element: <AboutPage /> },
    ],
  },
]);

export default function App() {
  return <RouterProvider router={router} />;
}
