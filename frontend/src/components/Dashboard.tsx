import React, { useEffect, useState } from "react";
import "./Dashboard.css";

interface News {
  title: string;
  description: string;
  image: string;
  url: string;
  publishedAt: string;
  source: string;
}

const Dashboard: React.FC = () => {
  const [news, setNews] = useState<News[]>([]);
  const [filteredNews, setFilteredNews] = useState<News[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  const fetchNews = async () => {
    try {
      setLoading(true);

      const response = await fetch("http://localhost:8000/api/news");

      const data = await response.json();

      setNews(data.news || []);
      setFilteredNews(data.news || []);
    } catch (err) {
      console.log(err);
    }

    setLoading(false);
  };

  useEffect(() => {
    fetchNews();

    // Refresh every 5 minutes
    const interval = setInterval(fetchNews, 300000);

    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const result = news.filter((item) =>
      (
        item.title +
        item.description +
        item.source
      )
        .toLowerCase()
        .includes(search.toLowerCase())
    );

    setFilteredNews(result);
  }, [search, news]);

  return (
    <div className="dashboard">
      <div className="header">
        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <h1 style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <rect x="3" y="3" width="7" height="7" rx="1" />
              <rect x="14" y="3" width="7" height="7" rx="1" />
              <rect x="14" y="14" width="7" height="7" rx="1" />
              <rect x="3" y="14" width="7" height="7" rx="1" />
            </svg>
            Aadhira Dashboard
          </h1>
          <span className="chat-subtitle-pill">Legal News</span>
        </div>

        <button onClick={fetchNews} style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="23 4 23 10 17 10" />
            <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
          </svg>
          Refresh
        </button>
      </div>

      <input
        type="text"
        placeholder="Search legal news..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="search"
      />

      {loading ? (
        <h2 className="loading">
          Loading Latest Legal News...
        </h2>
      ) : (
        <div className="news-grid">

          {filteredNews.map((item, index) => (

            <div className="card" key={index}>

              

              <div className="card-body">

                <h2>{item.title}</h2>

                <p>
                  {item.description}
                </p>

                <div className="bottom">

                  <span>
                    {item.source}
                  </span>

                  <span>
                    {new Date(item.publishedAt).toLocaleDateString()}
                  </span>

                </div>

                <button
                  onClick={() =>
                    window.open(item.url, "_blank")
                  }
                >
                  Read More
                </button>

              </div>

            </div>

          ))}

        </div>
      )}

    </div>
  );
};

export default Dashboard;