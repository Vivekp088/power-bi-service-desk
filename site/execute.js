self.onmessage = async ({ data }) => {
  try {
    if (data.lang === "sql") {
      const SQL = await initSqlJs({ wasmBinary: data.wasm });
      const db = new SQL.Database(data.db);
      db.exec("PRAGMA query_only=ON;PRAGMA trusted_schema=OFF;");
      const statement = data.code.trim().replace(/;$/, "");
      if (!/^(SELECT|WITH)\s/i.test(statement) || statement.includes(";"))
        throw Error("Enter a single SELECT or WITH query.");
      const stmt = db.prepare(statement);
      const columns = stmt.getColumnNames();
      if (columns.length > 30) throw Error("Choose at most 30 columns.");
      const rows = [];
      while (rows.length < 101 && stmt.step())
        rows.push(stmt.get().map((v) => String(v ?? "NULL").slice(0, 300)));
      stmt.free();
      db.close();
      postMessage({ columns, rows });
    } else {
      let output = "";
      Sk.configure({
        __future__: Sk.python3,
        execLimit: 4000,
        output: (s) => {
          if (output.length + s.length > 16000) throw Error("Limit output to 16,000 characters.");
          output += s;
        },
        read: (name) => {
          const file = Sk.builtinFiles.files[name];
          if (file === undefined) throw Error("Module unavailable in this browser runtime.");
          return file;
        },
      });
      const src =
        "tickets = " + JSON.stringify(data.rows).replaceAll(":null", ":None") + "\n" + data.code;
      await Sk.misceval.asyncToPromise(() => Sk.importMainWithBody("<lab>", false, src, true));
      postMessage({ output: output || "Use print() to display a result." });
    }
  } catch (e) {
    postMessage({ error: String(e).slice(0, 600) });
  }
};
