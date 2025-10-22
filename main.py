import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal
import database as db

# ==================== STYLING ====================
COLORS = {
    'primary': '#2C3E50', 'secondary': '#3498DB', 'success': '#27AE60',
    'danger': '#E74C3C', 'warning': '#F39C12', 'light': '#ECF0F1',
    'white': '#FFFFFF', 'dark': '#1A252F', 'accent': '#9B59B6',
    'bg': '#F5F7FA', 'card': '#FFFFFF', 'border': '#BDC3C7',
    'text': '#2C3E50', 'text_light': '#7F8C8D'
}

FONTS = {
    'title': ('Segoe UI', 24, 'bold'),
    'heading': ('Segoe UI', 16, 'bold'),
    'subheading': ('Segoe UI', 12, 'bold'),
    'body': ('Segoe UI', 10),
    'small': ('Segoe UI', 9),
    'button': ('Segoe UI', 10, 'bold')
}

current_user = None
tree = None
history_tree = None

root = tk.Tk()
root.title("🏦 Ascendion Bank")
root.geometry("1100x750")
root.configure(bg=COLORS['bg'])

# WIDGETS
class ModernButton(tk.Button):
    def __init__(self, parent, text, command=None, style='primary', **kwargs):
        color = COLORS.get(style, COLORS['primary'])
        super().__init__(parent, text=text, command=command, bg=color, fg=COLORS['white'],
                         font=FONTS['button'], relief='flat', cursor='hand2',
                         padx=20, pady=10, borderwidth=0, **kwargs)
        self.default_bg = color
        self.bind('<Enter>', lambda e: self.config(bg=self.adjust_color(color)))
        self.bind('<Leave>', lambda e: self.config(bg=color))

    def adjust_color(self, color):
        color = color.lstrip('#')
        rgb = tuple(int(color[i:i+2],16) for i in (0,2,4))
        rgb = tuple(max(0,c-20) for c in rgb)
        return '#%02x%02x%02x' % rgb

class ModernEntry(tk.Entry):
    def __init__(self, parent, placeholder='', **kwargs):
        super().__init__(parent, font=FONTS['body'], relief='solid', borderwidth=1,
                         highlightthickness=2, highlightbackground=COLORS['border'],
                         highlightcolor=COLORS['secondary'], **kwargs)
        self.placeholder = placeholder
        self.placeholder_active = False
        if placeholder:
            self.insert(0, placeholder)
            self.config(fg=COLORS['text_light'])
            self.placeholder_active = True
        self.bind('<FocusIn>', self.on_focus_in)
        self.bind('<FocusOut>', self.on_focus_out)

    def on_focus_in(self, e):
        if self.placeholder_active:
            self.delete(0, 'end')
            self.config(fg=COLORS['text'])
            self.placeholder_active = False

    def on_focus_out(self, e):
        if not self.get():
            self.insert(0, self.placeholder)
            self.config(fg=COLORS['text_light'])
            self.placeholder_active = True

    def get_value(self):
        return '' if self.placeholder_active else self.get()

class CardFrame(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=COLORS['card'], relief='flat', borderwidth=1,
                         highlightbackground=COLORS['border'], highlightthickness=1, **kwargs)

# ==================== LOGIN ====================
def show_login():
    login_frame = tk.Frame(root, bg=COLORS['bg'])
    login_frame.pack(expand=True, fill='both')
    tk.Label(login_frame, text='🏦 Ascendion bank Login', font=FONTS['title'], bg=COLORS['bg'], fg=COLORS['primary']).pack(pady=50)
    form_frame = CardFrame(login_frame)
    form_frame.pack(padx=150, pady=20, fill='x')

    tk.Label(form_frame, text='Email:', font=FONTS['subheading'], bg=COLORS['card']).grid(row=0, column=0, sticky='w', padx=20, pady=15)
    email_entry = ModernEntry(form_frame, placeholder='Enter email', width=35)
    email_entry.grid(row=0, column=1, padx=20, pady=15)

    tk.Label(form_frame, text='Password:', font=FONTS['subheading'], bg=COLORS['card']).grid(row=1, column=0, sticky='w', padx=20, pady=15)
    password_entry = ModernEntry(form_frame, placeholder='Enter password', show='*', width=35)
    password_entry.grid(row=1, column=1, padx=20, pady=15)

    def login():
        global current_user
        email = email_entry.get_value()
        password = password_entry.get_value()                                                                #input validation
        if not email or not password:
            messagebox.showwarning('Error', 'Please enter both email and password!')
            return
        user = db.authenticate_user(email, password)
        if not user:
            messagebox.showerror('Login Failed', 'Invalid credentials!')
            return
        current_user = user
        messagebox.showinfo('Welcome', f'Hello {user["role"].title()}!')
        login_frame.destroy()
        show_main_app()

    ModernButton(form_frame, text='✅ Login', command=login, style='success').grid(row=2, column=1, pady=30, sticky='e', padx=20)

# ==================== MAIN APP ====================
def show_main_app():
    style = ttk.Style()
    style.theme_use('clam')
    style.configure('TNotebook.Tab', padding=[20,10], font=FONTS['subheading'])
    notebook = ttk.Notebook(root)
    notebook.pack(expand=True, fill='both', padx=10, pady=10)

    home = tk.Frame(notebook, bg=COLORS['bg'])
    cust = tk.Frame(notebook, bg=COLORS['bg'])
    txn = tk.Frame(notebook, bg=COLORS['bg'])
    transfer = tk.Frame(notebook, bg=COLORS['bg'])
    history = tk.Frame(notebook, bg=COLORS['bg'])

    notebook.add(home, text='📊 Dashboard')
    notebook.add(cust, text='👤 Add Customer')
    notebook.add(txn, text='💰 Transactions')
    notebook.add(transfer, text='🔄 Transfer')
    notebook.add(history, text='📜 History')

    # ---------- Dashboard ----------
    global tree
    tk.Label(home, text="🏦 Account Dashboard", font=FONTS['title'], bg=COLORS['bg']).pack(pady=10)
    card = CardFrame(home)
    card.pack(expand=True, fill='both', padx=20, pady=10)
    cols = ("ID", "Account No", "Customer", "Type", "Balance")
    tree = ttk.Treeview(card, columns=cols, show='headings')
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, anchor='center')
    tree.pack(expand=True, fill='both')

    def refresh_accounts():
        for row in tree.get_children():
            tree.delete(row)
        data = db.get_accounts()                                       #list data fetch from the db
        for acc in data:
            tree.insert('', 'end', values=(acc['account_id'], acc['account_number'], f"{acc['first_name']} {acc['last_name']}", acc['account_type'], f"₹{acc['balance']:,}"))

    ModernButton(home, text="🔄 Refresh", command=refresh_accounts, style='success').pack(pady=10)

    # ---------- Customer Form ----------
    def create_customer_form():
        form = CardFrame(cust)
        form.pack(padx=50, pady=30, fill='x')
        f_name = ModernEntry(form, placeholder='First Name')
        l_name = ModernEntry(form, placeholder='Last Name')
        email = ModernEntry(form, placeholder='Email')
        phone = ModernEntry(form, placeholder='Phone')
        acc_type = ttk.Combobox(form, values=['savings','current'], state='readonly')
        acc_type.set('savings')
        f_name.grid(row=0, column=0, padx=10,pady=10)
        l_name.grid(row=0, column=1, padx=10,pady=10)
        email.grid(row=1, column=0, padx=10,pady=10)
        phone.grid(row=1, column=1, padx=10,pady=10)
        acc_type.grid(row=2, column=0, padx=10,pady=10)

        def add_customer():
            fn, ln, em, ph, tp = f_name.get_value(), l_name.get_value(), email.get_value(), phone.get_value(), acc_type.get()
            if not fn or not ln or not em:
                messagebox.showwarning("Error","Please fill all required fields")
                return
            db.create_customer(fn,ln,em,ph,tp)
            messagebox.showinfo("Success","Customer added successfully!")
            refresh_accounts()

        ModernButton(form, text="➕ Add Customer", command=add_customer, style='success').grid(row=3,column=1,pady=20, sticky='e')

    # Transaction Form abstarction.
    def create_transaction_form():
        form = CardFrame(txn)
        form.pack(padx=50,pady=30, fill='x')
        acc_id = ModernEntry(form, placeholder='Account ID')
        amount = ModernEntry(form, placeholder='Amount')
        txn_type = ttk.Combobox(form, values=['deposit','withdraw'], state='readonly')
        txn_type.set('deposit')
        acc_id.grid(row=0,column=0,padx=10,pady=10)
        amount.grid(row=0,column=1,padx=10,pady=10)
        txn_type.grid(row=1,column=0,padx=10,pady=10)

        def process_txn():
            aid = acc_id.get_value()
            amt = amount.get_value()
            ttype = txn_type.get()
            if not aid or not amt:
                messagebox.showwarning("Error","Please fill all fields")
                return
            try:
                aid = int(aid)
                amt = Decimal(amt)
                db.process_transaction(aid, ttype, amt)
                messagebox.showinfo("Success", f"{ttype.title()} completed!")
                refresh_accounts()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ModernButton(form, text="💰 Submit", command=process_txn, style='success').grid(row=2,column=1,pady=20, sticky='e')

    # ---------- Transfer Form ----------
    def create_transfer_form():
        form = CardFrame(transfer)
        form.pack(padx=50,pady=30, fill='x')
        from_acc = ModernEntry(form, placeholder='From Account ID')
        to_acc = ModernEntry(form, placeholder='To Account ID')
        amt = ModernEntry(form, placeholder='Amount')
        from_acc.grid(row=0,column=0,padx=10,pady=10)
        to_acc.grid(row=0,column=1,padx=10,pady=10)
        amt.grid(row=1,column=0,padx=10,pady=10)

        def do_transfer():
            f, t, a = from_acc.get_value(), to_acc.get_value(), amt.get_value()
            if not f or not t or not a:
                messagebox.showwarning("Error","All fields required!")
                return
            try:
                db.transfer(int(f), int(t), Decimal(a))
                messagebox.showinfo("Success","Transfer completed!")
                refresh_accounts()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        ModernButton(form, text="🔄 Transfer", command=do_transfer, style='success').grid(row=2,column=1,pady=20, sticky='e')

    # ---------- History View ----------
    def create_history_view():
        global history_tree
        card = CardFrame(history)
        card.pack(expand=True, fill='both', padx=20,pady=10)
        cols = ("Txn ID","Account","Type","Amount","Date")
        history_tree = ttk.Treeview(card, columns=cols, show='headings')
        for c in cols:
            history_tree.heading(c, text=c)
            history_tree.column(c, anchor='center')
        history_tree.pack(expand=True, fill='both')

        def load_history():
            for row in history_tree.get_children():
                history_tree.delete(row)
            data = db.get_transaction_history()
            for h in data:
                history_tree.insert('', 'end', values=(h['txn_id'], h['account_id'], h['type'], f"₹{h['amount']}", h['date']))

        ModernButton(history, text="📜 Load History", command=load_history, style='secondary').pack(pady=10)

    # ---------- Initialize Tabs ----------
    create_customer_form()
    create_transaction_form()
    create_transfer_form()
    create_history_view()
    refresh_accounts()

# ==================== START ====================
show_login()
root.mainloop()
