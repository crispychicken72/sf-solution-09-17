import React, { useState, useEffect } from 'react';

interface Match {
  start: number;
  end: number;
  match: string;
}

function App() {
  const [sequence, setSequence] = useState<string>('');
  const [regexInput, setRegexInput] = useState('');
  const [page, setPage] = useState('');
  const [perPage, setPerPage] = useState('');
  const [isGlobalRegexChecked, setIsGlobalRegexChecked] = useState(false);
  const [matches, setMatches] = useState<Match[]>([]);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const fetchSequence = async () => {
      try {
        const params = new URLSearchParams({
          db: 'nucleotide',
          id: '30271926',
          rettype: 'fasta',
          retmode: 'xml',
        });
        const response = await fetch(`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?${params}`);
        const data = await response.text();
        // remove headers
        const seqMatch = data.match(/<TSeq_sequence>([ACGTNacgtn]+)<\/TSeq_sequence>/); // was annoying to find out
        if (seqMatch) {
          setSequence(seqMatch[1]);
        } else {
          console.warn('Sequence not found in response');
        }
      } catch (err) {
        console.error('Error fetching sequence:', err);
      }
    };

    fetchSequence();
  }, []);

  const handleRegexSubmit = async () => {
    setLoading(true);
    setMatches([]);
    setTaskId(null);

    try {
      // 1️⃣ POST regex to backend
      const postResponse = await fetch(
        'http://127.0.0.1:8000/api/v1/nucleotide-sequence/30271926/regex-match',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            regex_pattern: regexInput,
            flags: { global_match: isGlobalRegexChecked },
          }),
        }
      );

      const postData = await postResponse.json();
      console.log('POST response data:', postData);
      const id = postData.task_id;
      setTaskId(id);

      // 2️⃣ GET regex result
      const base_get_request = `http://127.0.0.1:8000/api/v1/nucleotide-sequence/regex-result/${id}`;
      const queryParams = new URLSearchParams();
      if (page) queryParams.append('page', page);
      if (perPage) queryParams.append('per_page', perPage);
      const fullGetUrl = `${base_get_request}?${queryParams.toString()}`;

      console.log('Full GET URL:', fullGetUrl);
      const getResponse = await fetch(fullGetUrl);
      console.log('calling GET response data');
      const getData = await getResponse.json();
      console.log('GET response data:', getData);

      // Assume API returns matches in format [{start: number, end: number}]
      setMatches(getData.matches_for_page ?? getData.data?.matches_for_page ?? []);
    } catch (err) {
      console.error('Error fetching regex result:', err);
      setMatches([]);
    } finally {
      setLoading(false);
    }
  };

  // Function to render sequence with highlighted matches
  const renderHighlightedSequence = () => {
    if (!matches || matches.length === 0) return sequence;

    const elements: React.ReactNode[] = [];
    let lastIndex = 0;

    matches.sort((a, b) => a.start - b.start);

    matches.forEach((m, idx) => {
      if (m.start > lastIndex) {
        elements.push(sequence.slice(lastIndex, m.start));
      }
      elements.push(
        <span key={idx} style={{ backgroundColor: 'yellow', fontWeight: 'bold' }}>
          {sequence.slice(m.start, m.end)}
        </span>
      );
      lastIndex = m.end;
    });

    if (lastIndex < sequence.length) {
      elements.push(sequence.slice(lastIndex));
    }

    return elements;
  };

  return (
    <div style={{ padding: '1rem', fontFamily: 'sans-serif' }}>
      <h1>Regex Matcher</h1>

      <div style={{ marginBottom: '1rem' }}>
        regex pattern
        <input
          type="text"
          value={regexInput}
          onChange={(e) => setRegexInput(e.target.value)}
          placeholder="Enter regex"
          style={{ width: '300px', marginRight: '0.5rem' }}
        />
        <label>
          <input
            type="checkbox"
            checked={isGlobalRegexChecked}
            onChange={(e) => setIsGlobalRegexChecked(e.target.checked)}
          />
          Global
        </label>

        &nbsp;

        page number
        <input
          type="number"
          value={page}
          onChange={(e) => setPage(e.target.value)}
          placeholder="Enter page number"
          style={{ width: '70px', marginRight: '0.5rem' }}
        />

        amount per page
        <input
          type="number"
          value={perPage}
          onChange={(e) => setPerPage(e.target.value)}
          placeholder="Enter how many per page"
          style={{ width: '70px', marginRight: '0.5rem' }}
        />
        <button onClick={handleRegexSubmit} style={{ marginLeft: '0.5rem' }}>
          Submit
        </button>
      </div>

      {loading && <p>Loading matches...</p>}
      {taskId && <p>Task ID: {taskId}</p>}

      <div style={{ marginBottom: '1rem' }}>
        <h2>Matches</h2>
        {matches.length > 0 ? (
          <ul>
            {matches.map((m, idx) => (
              <li key={idx}>
                Start: {m.start}, End: {m.end}, Match: {m.match}
              </li>
            ))}
          </ul>
        ) : (
          !loading && <p>No matches found</p>
        )}

      </div>

      <div>
        <h2>Nucleotide Sequence</h2>
        <pre style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
          {renderHighlightedSequence()}
        </pre>
      </div>

    </div>
  );
}

export default App;
