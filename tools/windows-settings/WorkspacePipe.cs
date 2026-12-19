using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Threading;

namespace LanCoveSettings
{
    sealed class WorkspacePipe : IDisposable
    {
        readonly StreamReader input = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false, true));
        readonly StreamWriter output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false, true)) { AutoFlush = true };
        readonly JavaScriptSerializer writer = new JavaScriptSerializer { MaxJsonLength = 65536 };
        readonly Dictionary<int, TaskCompletionSource<Record>> waiting = new Dictionary<int, TaskCompletionSource<Record>>();
        readonly Dispatcher dispatcher;
        bool closed;
        int sequence;
        public event Action<string> Activate;
        public event Action Disconnected;

        public WorkspacePipe(Dispatcher dispatcher)
        {
            this.dispatcher = dispatcher;
            new Thread(Read) { IsBackground = true, Name = "LAN-COVE settings replies" }.Start();
        }

        public Task<Record> Request(string operation, object body = null)
        {
            var result = new TaskCompletionSource<Record>();
            if (closed)
            {
                result.SetException(new IOException("与存储库服务的连接已关闭。"));
                return result.Task;
            }
            int id = ++sequence;
            waiting.Add(id, result);
            try
            {
                output.WriteLine(writer.Serialize(new { id = id, operation = operation, body = body ?? new { } }));
            }
            catch (IOException ex)
            {
                waiting.Remove(id);
                result.SetException(ex);
            }
            return result.Task;
        }

        void Read()
        {
            var reader = new JavaScriptSerializer { MaxJsonLength = 4 * 1024 * 1024 };
            try
            {
                string line;
                while ((line = input.ReadLine()) != null)
                {
                    var reply = new Record(reader.DeserializeObject(line));
                    dispatcher.BeginInvoke(new Action(delegate { Receive(reply); }));
                }
            }
            catch (IOException) { }
            catch (ArgumentException) { }
            catch (InvalidOperationException) { }
            finally
            {
                dispatcher.BeginInvoke(new Action(delegate {
                    Dispose();
                    if (Disconnected != null) Disconnected();
                }));
            }
        }

        void Receive(Record message)
        {
            if (message.String("event") == "show")
            {
                if (Activate != null) Activate(message.String("page"));
                return;
            }
            int id = message.Integer("id");
            TaskCompletionSource<Record> call;
            if (!waiting.TryGetValue(id, out call)) return;
            waiting.Remove(id);
            var error = message.String("error");
            if (error.Length != 0) call.SetException(new InvalidOperationException(error));
            else call.SetResult(message.Child("result"));
        }

        public void Dispose()
        {
            if (closed) return;
            closed = true;
            var pending = waiting.Values.ToList();
            waiting.Clear();
            foreach (var call in pending)
                call.TrySetException(new IOException("与存储库服务的连接已关闭。"));
            output.Dispose();
        }
    }

    sealed class Record
    {
        readonly IDictionary<string, object> values;

        public Record(object value)
        {
            values = value as IDictionary<string, object>;
        }

        public bool Exists { get { return values != null; } }

        object Get(string key)
        {
            object part;
            return values != null && values.TryGetValue(key, out part) ? part : null;
        }

        public string String(string key) { return Get(key) as string ?? ""; }
        public bool Flag(string key) { return object.Equals(Get(key), true); }
        public long Number(string key)
        {
            var item = Get(key);
            return item is int || item is long ? Convert.ToInt64(item) : -1;
        }
        public long Timestamp(string key)
        {
            // Python time.time() includes fractional seconds.
            object item = Get(key);
            if (!(item is int || item is long || item is decimal || item is double)) return 0;
            double seconds = Convert.ToDouble(item);
            return seconds > 0 && seconds < 253402300800d ? (long)seconds : 0;
        }
        public int Integer(string key) { return (int) Number(key); }
        public Record Child(string key) { return new Record(Get(key)); }
        public IEnumerable<Record> List(string key)
        {
            var items = Get(key) as object[];
            return items == null ? Enumerable.Empty<Record>() : items.Select(o => new Record(o));
        }
    }
}
