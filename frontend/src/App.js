import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import Header from "@/components/Header";
import Home from "@/pages/Home";
import StoryPage from "@/pages/StoryPage";
import Library from "@/pages/Library";

function App() {
  return (
    <div className="App grain">
      <BrowserRouter>
        <Header />
        <main className="relative z-10">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/story/:id" element={<StoryPage />} />
            <Route path="/library" element={<Library />} />
          </Routes>
        </main>
      </BrowserRouter>
      <Toaster richColors theme="dark" position="bottom-right" />
    </div>
  );
}

export default App;
