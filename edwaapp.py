import streamlit as st, pandas as pd, os, hashlib, secrets, string, io
from datetime import date, timedelta, datetime
st.set_page_config(page_title="Edwa App",page_icon="🛒",layout="wide")
SHOPS="shops.csv";PRODUCTS="products.csv";SALES="sales.csv";DEBTS="debts.csv";EXPENSES="expenses.csv";AUDIT="audit.csv";PAYMENTS_MADE="payments_made.csv";FEEDBACK="feedback.csv";PROOF="payment_proofs.csv";BROADCAST="broadcast.csv";SUPPLIERS="suppliers.csv";STAFF="staff.csv";ADJUST="adjustments.csv";CLOSING="closing.csv";EXPIRY="expiry.csv"
SUPA=None
try:
    from supabase import create_client
    if "SUPABASE_URL" in st.secrets and "SUPABASE_KEY" in st.secrets: SUPA=create_client(st.secrets["SUPABASE_URL"],st.secrets["SUPABASE_KEY"])
except Exception: SUPA=None
def load(f,cols):
    if SUPA:
        try:
            r=SUPA.table("edwa_data").select("*").eq("name",f).execute().data
            if r and r[0].get("data"):
                df=pd.read_csv(io.StringIO(r[0]["data"]),dtype=str).fillna("")
                for c in cols:
                    if c not in df.columns: df[c]=""
                return df[cols]
            return pd.DataFrame(columns=cols)
        except Exception: pass
    if os.path.exists(f):
        df=pd.read_csv(f,dtype=str).fillna("")
        for c in cols:
            if c not in df.columns: df[c]=""
        return df[cols]
    return pd.DataFrame(columns=cols)
def save(df,f):
    if SUPA:
        try: SUPA.table("edwa_data").upsert({"name":f,"data":df.to_csv(index=False)}).execute();return True
        except Exception as e: st.error(f"Supabase save failed: {e}");return False
    df.to_csv(f,index=False);return True
def hp(p,phone): return hashlib.sha256((phone.strip()+"|"+p).encode()).hexdigest()
def strong(p): return len(p)>=8 and any(c.isupper() for c in p) and any(c.islower() for c in p) and any(c.isdigit() for c in p) and any(not c.isalnum() for c in p)
def audit(s,a,d):
    df=load(AUDIT,["datetime","shop_name","action","details"]);df=pd.concat([df,pd.DataFrame([{"datetime":str(datetime.now()),"shop_name":s,"action":a,"details":d}])],ignore_index=True);save(df,AUDIT)
shops=load(SHOPS,["shop_name","owner_name","owner_phone","owner_password","recovery_code","expiry_date"])
products=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"])
sales=load(SALES,["date","shop_name","product_name","quantity","amount","payment_type","customer_name"])
debts=load(DEBTS,["date","shop_name","customer_name","customer_phone","product_name","amount_owed","amount_paid","balance"])
expenses=load(EXPENSES,["date","shop_name","expense_name","amount"])
st.title("🛒 EDWA APP Version 3.7");st.subheader("Shop Record Book for Ghana");st.write("No book. Know your sales, stock and debtors.");st.divider()
if "admin_logged" not in st.session_state: st.session_state.admin_logged=False
if "tries" not in st.session_state: st.session_state.tries=0
if st.session_state.get("admin_logged"):
    st.header("🔐 Edwa Admin Panel")
    if not st.session_state.admin_logged:
        ap=st.text_input("Enter Admin Password",type="password",key="admin_pass")
        if st.button("Login",key="admin_btn"):
            admin_pw="CHANGE_ME_IN_SECRETS_2026@"
            try:
                if "ADMIN_PASSWORD" in st.secrets: admin_pw=str(st.secrets["ADMIN_PASSWORD"])
            except Exception: pass
            if ap==admin_pw: st.session_state.admin_logged=True;st.rerun()
            else: st.error("Wrong password")
    else:
        st.success("Welcome Admin")
        amenu=st.selectbox("☰ Admin Menu - Choose Option",["Admin Dashboard","All Shops","Active Shops","Expired Shops","Search Shop","Activate Shop","Reset Shop Password","All Products","All Sales","All Debtors","All Expenses","Payments Made","Statistics","Broadcast Message","Messages / Feedback","Payment Proofs","Audit Log","Reports / Backup","Supabase Status"],key="admin_menu")
        st.header(amenu)
        c1,c2,c3,c4=st.columns(4);c1.metric("Total Shops",len(shops));c2.metric("Products",len(products));c3.metric("Sales Records",len(sales));c4.metric("Debtors",len(debts))
        st.subheader("Recent Sales (All Shops)");st.dataframe(sales.tail(20),use_container_width=True)
        st.subheader("Recent Products (All Shops)");st.dataframe(products.tail(20),use_container_width=True)
        st.subheader("Debtors (All Shops)");st.dataframe(debts.tail(20),use_container_width=True)
        st.subheader("Expenses (All Shops)");st.dataframe(expenses.tail(20),use_container_width=True)
        st.subheader("Payments Made (All Shops)");pm=load(PAYMENTS_MADE,["date","shop_name","person_name","person_phone","reason","amount","payment_method","cheque_number","transaction_id"]);st.dataframe(pm.tail(20),use_container_width=True)
        st.subheader("Audit Log");au=load(AUDIT,["datetime","shop_name","action","details"]);st.dataframe(au.tail(50),use_container_width=True)
        st.subheader("Expired / Active Shops");st.dataframe(shops[["shop_name","owner_name","owner_phone","expiry_date"]],use_container_width=True)
        if st.button("Logout",key="admin_out"): st.session_state.admin_logged=False;st.query_params.clear();st.rerun()
        st.dataframe(shops.drop(columns=["owner_password","recovery_code"]),use_container_width=True)
        if not shops.empty:
            s=st.selectbox("Select Shop",shops["shop_name"].tolist(),key="admin_shop")
            if st.button("Activate 30 Days",key="admin_act"):
                ex=str(date.today()+timedelta(days=30));shops.loc[shops["shop_name"]==s,"expiry_date"]=ex;save(shops,SHOPS);audit(s,"Admin Activate",ex);st.success(f"{s} activated until {ex}")
            npw=st.text_input("New Owner Password",type="password",key="admin_new")
            if st.button("Reset Password",key="admin_reset"):
                if not strong(npw): st.error("Use 8+ characters: big letter, small letter, number and sign, e.g. Edwa2026@")
                else:
                    ph=shops.loc[shops["shop_name"]==s,"owner_phone"].iloc[0];shops.loc[shops["shop_name"]==s,"owner_password"]=hp(npw,ph);save(shops,SHOPS);st.success("Password reset")
        st.header("Admin Statistics");c1,c2,c3=st.columns(3);c1.metric("Total Shops",len(shops));c2.metric("Total Products",len(products));c3.metric("Total Sales Records",len(sales));st.caption(f"Supabase connected: {SUPA is not None}")
        q=st.text_input("Search Shop / Owner / Phone",key="admin_search")
        if q: st.dataframe(shops[shops.apply(lambda r:q.lower() in " ".join(r.astype(str)).lower(),axis=1)].drop(columns=["owner_password","recovery_code"],errors="ignore"),use_container_width=True)
        st.header("Broadcast Message to All Shops");bmsg=st.text_area("Announcement",key="b_msg")
        if st.button("Send Broadcast",key="b_btn"):
            df=load(BROADCAST,["date","message"]);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"message":bmsg}])],ignore_index=True);save(df,BROADCAST);st.success("Broadcast sent")
        st.header("Messages / Feedback");fdf=load(FEEDBACK,["date","shop_name","category","message"]);
        if not fdf.empty: st.dataframe(fdf.tail(100),use_container_width=True)
        st.header("Payment Proofs");pdf_=load(PROOF,["date","shop_name","amount","txn","phone"]);
        if not pdf_.empty: st.dataframe(pdf_.tail(100),use_container_width=True)
        for label,df,fn in [("Shops",shops,"shops.csv"),("Products",products,"products.csv"),("Sales",sales,"sales.csv"),("Debts",debts,"debts.csv")]:
            if not df.empty: st.download_button(f"Download {label} Backup",df.to_csv(index=False).encode(),fn,"text/csv",key=f"bk_{label}")
    st.stop()
if "logged_shop" not in st.session_state: st.session_state.logged_shop=""
if st.session_state.logged_shop=="":
    tab1,tab2,tab3=st.tabs(["Shop Login","Create Shop","Admin Login"])
    with tab1:
        st.header("Shop Login");lp=st.text_input("Owner Phone Number",key="login_phone");lw=st.text_input("Owner Password",type="password",key="login_pass")
        if st.button("Login",key="login_btn"):
            if st.session_state.tries>=5: st.error("Too many wrong tries. Use Forgot Password or WhatsApp +233246963816")
            else:
                m=shops[(shops["owner_phone"]==lp)&(shops["owner_password"]==hp(lw,lp))]
                if m.empty: st.session_state.tries+=1;st.error(f"Wrong phone or password. Tries {st.session_state.tries}/5")
                else: st.session_state.tries=0;st.session_state.logged_shop=m.iloc[0]["shop_name"];audit(st.session_state.logged_shop,"Login",lp);st.rerun()
        st.divider();st.subheader("Forgot Password?")
        st.info("Forgot password? WhatsApp admin +233246963816 for reset. Admin can reset in Admin Panel.")
    with tab2:
        st.header("Create Your Shop");sn=st.text_input("Shop Name e.g. Ama Provision Shop",key="create_shop");on=st.text_input("Owner Name",key="create_owner");op=st.text_input("Owner Phone Number",key="create_phone")
        pw=st.text_input("Create Password (8+ characters: big letter, small letter, number and sign, e.g. Edwa2026@)",type="password",key="create_pass");cp=st.text_input("Confirm Password",type="password",key="create_confirm")
        if st.button("Create Shop - Start 1 Month Free Trial",key="create_btn"):
            if "" in [sn,on,op,pw]: st.error("Fill all boxes")
            elif not strong(pw): st.error("Password too weak. Example Edwa2026@")
            elif pw!=cp: st.error("Passwords do not match")
            elif sn in shops["shop_name"].tolist(): st.error("Shop name already exists")
            elif op in shops["owner_phone"].tolist(): st.error("Phone already used")
            else:
                ex=str(date.today()+timedelta(days=30));shops=pd.concat([shops,pd.DataFrame([{"shop_name":sn,"owner_name":on,"owner_phone":op,"owner_password":hp(pw,op),"recovery_code":"","expiry_date":ex}])],ignore_index=True);save(shops,SHOPS);audit(sn,"Create Shop",op)
                st.success(f"Shop created. Trial ends {ex}. Go to Shop Login.")
    with tab3:
        st.header("Admin Login");ap2=st.text_input("Admin Password",type="password",key="admin_tab_pass")
        if st.button("Login as Admin",key="admin_tab_btn"):
            admin_pw="CHANGE_ME_IN_SECRETS_2026@"
            try:
                if "ADMIN_PASSWORD" in st.secrets: admin_pw=str(st.secrets["ADMIN_PASSWORD"])
            except Exception: pass
            if ap2==admin_pw: st.session_state.admin_logged=True;st.rerun()
            else: st.error("Wrong admin password")
    st.sidebar.info("Free Trial: 1 Month\nAfter trial: GHc 50 / month\nPay MoMo: 024 696 3816\nWhatsApp: +233246963816");st.stop()
my=st.session_state.logged_shop;row=shops[shops["shop_name"]==my].iloc[0]
st.sidebar.success(f"Shop: {my}");st.sidebar.write(f"Owner: {row['owner_name']}");st.sidebar.write(f"Expiry: {row['expiry_date']}")
if st.sidebar.button("Logout",key="out_btn"): st.session_state.logged_shop="";st.rerun()
try:
    if date.today()>pd.to_datetime(row["expiry_date"]).date(): st.error("Expired. Pay GHc 50 to MoMo 024 696 3816, WhatsApp +233246963816");st.stop()
except SystemExit: raise
except: pass
my_products=products[products["shop_name"]==my];my_sales=sales[sales["shop_name"]==my];my_debts=debts[debts["shop_name"]==my];my_exp=expenses[expenses["shop_name"]==my]
menu=st.selectbox("☰ Menu - Choose Option",["Home / Dashboard","Search Product","Add Product / Stock","Record Sale","Credit / Debtors","Record Expense","Profit Report","Transaction Summary","Daily Weekly Monthly Report","Customer Receipt","Suppliers","Staff / Workers","Barcode Search","Stock Adjustment","Cash MoMo Cheque Summary","Top Selling Products","Edit Delete Product","Edit Delete Sale","Product Expiry Dates","Reorder Alert","Customer Totals","Daily Cash Closing","Profit Per Product","Customers","Low Stock","Payment Proof / Renew","Send Message to Admin","Download Reports","Change Password"],key="menu")
st.sidebar.info("Pay MoMo: 024 696 3816\nWhatsApp: +233246963816")
bdf=load(BROADCAST,["date","message"])
if not bdf.empty: st.info("📢 Admin Announcement: "+str(bdf.iloc[-1]["message"]))
if menu=="Home / Dashboard":
    st.header(f"Dashboard - {my}");today_sales=my_sales[my_sales["date"]==str(date.today())]
    ts=pd.to_numeric(today_sales["amount"],errors="coerce").sum() if not today_sales.empty else 0
    total=pd.to_numeric(my_sales["amount"],errors="coerce").sum() if not my_sales.empty else 0
    debt_total=pd.to_numeric(my_debts["balance"],errors="coerce").sum() if not my_debts.empty else 0
    exp_total=pd.to_numeric(my_exp["amount"],errors="coerce").sum() if not my_exp.empty else 0
    c1,c2,c3,c4=st.columns(4);c1.metric("Today Sales GHc",f"{ts:,.2f}");c2.metric("Total Sales GHc",f"{total:,.2f}");c3.metric("Debtors Owe GHc",f"{debt_total:,.2f}");c4.metric("Expenses GHc",f"{exp_total:,.2f}");st.metric("Stock Value GHc",f"{(pd.to_numeric(my_products.get('selling_price',[]),errors='coerce').fillna(0)*pd.to_numeric(my_products.get('quantity',[]),errors='coerce').fillna(0)).sum():,.2f}");st.metric("Estimated Profit GHc",f"{total-exp_total:,.2f}")
    st.subheader("Recent Sales")
    if not my_sales.empty: st.dataframe(my_sales.tail(10),use_container_width=True)
    else: st.write("No sale yet.")
elif menu=="Add Product / Stock":
    st.header("Add Product / Stock");pn=st.text_input("Product Name e.g. Milo 400g",key="prod_name");cost=st.number_input("Cost Price GHc",min_value=0.0,step=1.0,key="prod_cost");sell=st.number_input("Selling Price GHc",min_value=0.0,step=1.0,key="prod_sell");qty=st.number_input("Quantity in Stock",min_value=0,step=1,key="prod_qty")
    if st.button("Save Product",key="prod_btn"):
        if pn=="": st.error("Type product name")
        else:
            allp=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"])
            mask=(allp["shop_name"]==my)&(allp["product_name"]==pn)
            if mask.any(): allp.loc[mask,["cost_price","selling_price","quantity"]]=[cost,sell,qty]
            else: allp=pd.concat([allp,pd.DataFrame([{"shop_name":my,"product_name":pn,"cost_price":cost,"selling_price":sell,"quantity":qty}])],ignore_index=True)
            save(allp,PRODUCTS);audit(my,"Add Product",pn);st.success(f"{pn} saved")
    st.dataframe(my_products,use_container_width=True)
elif menu=="Record Sale":
    st.header("Record Sale")
    if my_products.empty: st.warning("Add product first")
    else:
        sdate=st.date_input("Date",value=date.today(),key="sale_date");st.write(f"Time: {datetime.now().strftime('%H:%M')} | Shop: {my}")
        pn=st.selectbox("Select Product",my_products["product_name"].tolist(),key="sale_prod");prow=my_products[my_products["product_name"]==pn].iloc[0]
        unit=st.number_input("Selling Price GHc",min_value=0.0,step=0.5,value=float(prow["selling_price"] or 0),key="sale_unit");st.write(f"Stock left: {prow['quantity']}")
        qty=st.number_input("Quantity Sold",min_value=1,step=1,key="sale_qty");discount=st.number_input("Discount GHc",min_value=0.0,step=0.5,key="sale_disc");amt=max(unit*qty-discount,0);st.metric("Total Amount GHc",f"{amt:,.2f}")
        pay=st.selectbox("Payment Type",["Cash","MoMo","Cheque","Bank","Credit","Part Payment"],key="sale_pay")
        paid=st.number_input("Amount Paid GHc",min_value=0.0,step=1.0,value=float(amt),key="sale_paid");change=max(paid-amt,0);balance=max(amt-paid,0)
        st.write(f"Change to Give: GHc {change:,.2f} | Balance Owing: GHc {balance:,.2f}")
        txn=st.text_input("MoMo Transaction ID",key="sale_txn") if pay=="MoMo" else "";chq=st.text_input("Cheque Number",key="sale_chq") if pay=="Cheque" else ""
        cust=st.text_input("Customer Name",key="sale_cust");cphone=st.text_input("Customer Phone",key="sale_phone");soldby=st.text_input("Sold By",key="sale_by")
        if st.button("Save Sale",key="sale_btn"):
            if qty>float(prow["quantity"] or 0): st.error("Not enough stock")
            elif pay in ["Credit","Part Payment"] and not cust: st.error("Type customer name for credit/part payment")
            elif pay=="MoMo" and not txn: st.error("Type MoMo transaction ID")
            elif pay=="Cheque" and not chq: st.error("Type cheque number")
            else:
                cols=["date","shop_name","product_name","quantity","amount","payment_type","customer_name","customer_phone","unit_price","discount","amount_paid","balance","cheque_number","transaction_id","sold_by"]
                alls=load(SALES,cols);alls=pd.concat([alls,pd.DataFrame([{"date":str(sdate),"shop_name":my,"product_name":pn,"quantity":qty,"amount":amt,"payment_type":pay,"customer_name":cust,"customer_phone":cphone,"unit_price":unit,"discount":discount,"amount_paid":paid,"balance":balance,"cheque_number":chq,"transaction_id":txn,"sold_by":soldby}])],ignore_index=True);save(alls,SALES)
                allp=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"]);mask=(allp["shop_name"]==my)&(allp["product_name"]==pn);allp.loc[mask,"quantity"]=float(prow["quantity"])-qty;save(allp,PRODUCTS)
                if balance>0:
                    dcols=["date","shop_name","customer_name","customer_phone","product_name","amount_owed","amount_paid","balance","payment_method","cheque_number","transaction_id"]
                    alld=load(DEBTS,dcols);alld=pd.concat([alld,pd.DataFrame([{"date":str(sdate),"shop_name":my,"customer_name":cust,"customer_phone":cphone,"product_name":pn,"amount_owed":amt,"amount_paid":paid,"balance":balance,"payment_method":pay,"cheque_number":chq,"transaction_id":txn}])],ignore_index=True);save(alld,DEBTS)
                audit(my,"Record Sale",f"{pn} GHc {amt} {pay}");st.success(f"Sale saved {sdate} GHc {amt:,.2f}. Change GHc {change:,.2f}, Balance GHc {balance:,.2f}")
elif menu=="Credit / Debtors":
    st.header("Credit / Debtors - Who Owes You")
    owing=my_debts[pd.to_numeric(my_debts["balance"],errors="coerce")>0] if not my_debts.empty else my_debts
    if owing.empty: st.success("Nobody owes you.")
    else:
        st.dataframe(owing,use_container_width=True)
        labels=(owing["customer_name"]+" - GHc "+owing["balance"]+" - "+owing["product_name"]).tolist();sel=st.selectbox("Select Debtor to Pay",labels,key="debt_sel");idx=owing.index[labels.index(sel)]
        paid_now=st.number_input("Amount Paid Now GHc",min_value=1.0,step=1.0,key="debt_paid")
        if st.button("Save Payment",key="debt_btn"):
            alld=load(DEBTS,["date","shop_name","customer_name","customer_phone","product_name","amount_owed","amount_paid","balance"])
            alld.loc[idx,"amount_paid"]=float(alld.loc[idx,"amount_paid"] or 0)+paid_now;alld.loc[idx,"balance"]=max(float(alld.loc[idx,"amount_owed"])-float(alld.loc[idx,"amount_paid"]),0);save(alld,DEBTS);audit(my,"Debtor Paid",sel);st.success("Payment saved")
        st.subheader("WhatsApp Reminder")
        for i,r in owing.iterrows():
            ph=str(r["customer_phone"]).strip()
            if ph:
                pi="233"+ph[1:] if ph.startswith("0") else ph;msg=f"Hello {r['customer_name']}, please remember your credit GHc {r['balance']} at {my}. Thank you."
                st.markdown(f"[{r['customer_name']} - GHc {r['balance']} - Send WhatsApp](https://wa.me/{pi}?text={msg.replace(' ','%20')})")
elif menu=="Record Expense":
    st.header("Record Expense");en=st.text_input("Expense Name e.g. Transport, Light Bill",key="exp_name");amt=st.number_input("Amount GHc",min_value=1.0,step=1.0,key="exp_amt")
    if st.button("Save Expense",key="exp_btn"):
        alle=load(EXPENSES,["date","shop_name","expense_name","amount"]);alle=pd.concat([alle,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"expense_name":en,"amount":amt}])],ignore_index=True);save(alle,EXPENSES);audit(my,"Expense",f"{en} GHc {amt}");st.success("Expense saved")
    st.dataframe(my_exp,use_container_width=True)
elif menu=="Low Stock":
    st.header("Low Stock - Buy More")
    if my_products.empty: st.write("No product yet.")
    else:
        low=my_products[pd.to_numeric(my_products["quantity"],errors="coerce")<=5]
        if low.empty: st.success("Stock is fine. Nothing low.")
        else: st.warning("These are finishing (5 or less):");st.dataframe(low,use_container_width=True)
        st.subheader("All Stock");st.dataframe(my_products,use_container_width=True)
elif menu=="Search Product":
    st.header("Search Product");q=st.text_input("Type product name",key="search_q")
    res=my_products[my_products["product_name"].str.contains(q,case=False,na=False)] if q else my_products
    st.dataframe(res,use_container_width=True)
elif menu=="Profit Report":
    st.header("Profit Report");st.metric("Total Sales GHc",f"{pd.to_numeric(my_sales['amount'],errors='coerce').sum():,.2f}");st.metric("Total Expenses GHc",f"{pd.to_numeric(my_exp['amount'],errors='coerce').sum():,.2f}");st.metric("Profit GHc",f"{pd.to_numeric(my_sales['amount'],errors='coerce').sum()-pd.to_numeric(my_exp['amount'],errors='coerce').sum():,.2f}");st.dataframe(my_sales,use_container_width=True)
elif menu=="Transaction Summary":
    st.header("Transaction Summary")
    tsales=pd.to_numeric(my_sales["amount"],errors="coerce").sum() if not my_sales.empty else 0
    texp=pd.to_numeric(my_exp["amount"],errors="coerce").sum() if not my_exp.empty else 0
    tdebt=pd.to_numeric(my_debts["balance"],errors="coerce").sum() if not my_debts.empty else 0
    pm=load(PAYMENTS_MADE,["date","shop_name","person_name","person_phone","reason","amount","payment_method","cheque_number","transaction_id"]);mypm=pm[pm["shop_name"]==my] if not pm.empty else pm
    tpm=pd.to_numeric(mypm["amount"],errors="coerce").sum() if not mypm.empty else 0
    c1,c2,c3,c4=st.columns(4);c1.metric("Total Sales GHc",f"{tsales:,.2f}");c2.metric("Total Expenses GHc",f"{texp:,.2f}");c3.metric("Debtors Owe GHc",f"{tdebt:,.2f}");c4.metric("Payments Made GHc",f"{tpm:,.2f}")
    st.metric("Net (Sales - Expenses - Payments Made) GHc",f"{tsales-texp-tpm:,.2f}")
    st.subheader("Sales Transactions");st.dataframe(my_sales,use_container_width=True)
    st.subheader("Expense Transactions");st.dataframe(my_exp,use_container_width=True)
    st.subheader("Debtor Transactions");st.dataframe(my_debts,use_container_width=True)
    st.subheader("Payments Made Transactions");st.dataframe(mypm,use_container_width=True)
elif menu=="Daily Weekly Monthly Report":
    st.header("Daily / Weekly / Monthly Report");period=st.selectbox("Period",["Today","Last 7 Days","Last 30 Days","All"],key="rep_period")
    df=my_sales.copy()
    if not df.empty and period!="All":
        days={"Today":0,"Last 7 Days":7,"Last 30 Days":30}[period];df=df[pd.to_datetime(df["date"],errors="coerce")>=pd.Timestamp(date.today()-timedelta(days=days))]
    st.metric("Sales GHc",f"{pd.to_numeric(df['amount'],errors='coerce').sum() if not df.empty else 0:,.2f}");st.dataframe(df,use_container_width=True)
elif menu=="Customer Receipt":
    st.header("Customer Receipt")
    if my_sales.empty: st.info("No sale yet.")
    else:
        labels=(my_sales["date"]+" - "+my_sales["product_name"]+" - GHc "+my_sales["amount"]).tolist();sel=st.selectbox("Select Sale",labels,key="rec_sel");r=my_sales.iloc[labels.index(sel)]
        receipt=f"{my}\nReceipt\nDate: {r['date']}\nProduct: {r['product_name']}\nQuantity: {r['quantity']}\nAmount: GHc {r['amount']}\nPayment: {r['payment_type']}\nCustomer: {r['customer_name']}\nThank you!"
        st.text_area("Receipt",receipt,height=180);st.download_button("Download Receipt",receipt.encode(),"receipt.txt","text/plain");st.markdown(f"[Send Receipt on WhatsApp](https://wa.me/?text={receipt.replace(chr(10),'%0A').replace(' ','%20')})")
elif menu=="Suppliers":
    st.header("Suppliers / Goods Supplied");name=st.text_input("Supplier Name",key="sup_name");phone=st.text_input("Supplier Phone",key="sup_phone");goods=st.text_input("Goods Supplied e.g. Milo 400g",key="sup_goods")
    qty=st.number_input("Quantity Supplied",min_value=0.0,step=1.0,key="sup_qty");unit=st.number_input("Supply Unit Price GHc",min_value=0.0,step=0.5,key="sup_unit");total=qty*unit;st.metric("Total Amount GHc",f"{total:,.2f}")
    method=st.selectbox("Payment Method",["Cash","MoMo","Cheque","Bank","Credit - Not Paid Yet","Part Payment"],key="sup_method")
    paid=st.number_input("Amount Paid GHc",min_value=0.0,step=1.0,key="sup_paid");balance=max(total-paid,0);st.metric("Balance Owing Supplier GHc",f"{balance:,.2f}")
    chq=st.text_input("Cheque Number",key="sup_chq") if method=="Cheque" else "";txn=st.text_input("MoMo Transaction ID",key="sup_txn") if method=="MoMo" else ""
    cols=["date","shop_name","supplier_name","phone","goods","quantity","unit_price","total","payment_method","amount_paid","balance","cheque_number","transaction_id"]
    if st.button("Save Supplier Supply",key="sup_btn"):
        if not name or not goods: st.error("Type supplier name and goods")
        elif method=="Cheque" and not chq: st.error("Type cheque number")
        elif method=="MoMo" and not txn: st.error("Type MoMo transaction ID")
        else:
            df=load(SUPPLIERS,cols);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"supplier_name":name,"phone":phone,"goods":goods,"quantity":qty,"unit_price":unit,"total":total,"payment_method":method,"amount_paid":paid,"balance":balance,"cheque_number":chq,"transaction_id":txn}])],ignore_index=True);save(df,SUPPLIERS);st.success(f"Saved. Total GHc {total:,.2f}, Balance GHc {balance:,.2f}")
    df=load(SUPPLIERS,cols);mine=df[df["shop_name"]==my] if not df.empty else df
    if not mine.empty: st.metric("Total Owing Suppliers GHc",f"{pd.to_numeric(mine['balance'],errors='coerce').sum():,.2f}")
    st.dataframe(mine,use_container_width=True)
elif menu=="Staff / Workers":
    st.header("Staff / Workers");name=st.text_input("Staff Name",key="staff_name");phone=st.text_input("Staff Phone",key="staff_phone");role=st.selectbox("Role",["Sales Person","Manager","Helper"],key="staff_role")
    if st.button("Save Staff",key="staff_btn"):
        df=load(STAFF,["shop_name","staff_name","phone","role"]);df=pd.concat([df,pd.DataFrame([{"shop_name":my,"staff_name":name,"phone":phone,"role":role}])],ignore_index=True);save(df,STAFF);st.success("Staff saved")
    df=load(STAFF,["shop_name","staff_name","phone","role"]);st.dataframe(df[df["shop_name"]==my],use_container_width=True)
elif menu=="Barcode Search":
    st.header("Barcode / Product Code Search");code=st.text_input("Type barcode or product name",key="bar_code")
    res=my_products[my_products.apply(lambda r:code.lower() in " ".join(r.astype(str)).lower(),axis=1)] if code else my_products
    st.dataframe(res,use_container_width=True)
elif menu=="Stock Adjustment":
    st.header("Stock Adjustment - Damaged / Expired")
    if my_products.empty: st.info("No product yet.")
    else:
        prod=st.selectbox("Product",my_products["product_name"].tolist(),key="adj_prod");qty=st.number_input("Quantity to Remove",min_value=1,step=1,key="adj_qty");reason=st.selectbox("Reason",["Damaged","Expired","Lost","Other"],key="adj_reason")
        if st.button("Save Adjustment",key="adj_btn"):
            allp=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"]);mask=(allp["shop_name"]==my)&(allp["product_name"]==prod);allp.loc[mask,"quantity"]=str(max(int(float(allp.loc[mask,"quantity"].iloc[0] or 0))-qty,0));save(allp,PRODUCTS)
            df=load(ADJUST,["date","shop_name","product_name","quantity","reason"]);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"product_name":prod,"quantity":qty,"reason":reason}])],ignore_index=True);save(df,ADJUST);st.success("Stock adjusted")
    df=load(ADJUST,["date","shop_name","product_name","quantity","reason"]);st.dataframe(df[df["shop_name"]==my],use_container_width=True)
elif menu=="Cash MoMo Cheque Summary":
    st.header("Cash / MoMo / Cheque Summary")
    if not my_sales.empty:
        g=my_sales.copy();g["amount_num"]=pd.to_numeric(g["amount"],errors="coerce");st.dataframe(g.groupby("payment_type")["amount_num"].sum().reset_index(),use_container_width=True)
    st.dataframe(my_sales,use_container_width=True)
elif menu=="Top Selling Products":
    st.header("Top Selling Products")
    if not my_sales.empty:
        g=my_sales.copy();g["amount_num"]=pd.to_numeric(g["amount"],errors="coerce");g["qty_num"]=pd.to_numeric(g["quantity"],errors="coerce");st.dataframe(g.groupby("product_name")[["qty_num","amount_num"]].sum().sort_values("amount_num",ascending=False).reset_index(),use_container_width=True)
elif menu=="Edit Delete Product":
    st.header("Edit / Delete Product")
    if my_products.empty: st.info("No product yet.")
    else:
        pn=st.selectbox("Select Product",my_products["product_name"].tolist(),key="ed_prod");r=my_products[my_products["product_name"]==pn].iloc[0]
        cost=st.number_input("Cost Price GHc",min_value=0.0,value=float(r["cost_price"] or 0),key="ed_cost");sell=st.number_input("Selling Price GHc",min_value=0.0,value=float(r["selling_price"] or 0),key="ed_sell");qty=st.number_input("Quantity",min_value=0.0,value=float(r["quantity"] or 0),key="ed_qty")
        if st.button("Save Changes",key="ed_btn"):
            allp=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"]);m=(allp["shop_name"]==my)&(allp["product_name"]==pn);allp.loc[m,["cost_price","selling_price","quantity"]]=[cost,sell,qty];save(allp,PRODUCTS);st.success("Product updated")
        if st.button("Delete Product",key="del_prod_btn"):
            allp=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"]);allp=allp[~((allp["shop_name"]==my)&(allp["product_name"]==pn))];save(allp,PRODUCTS);st.success("Product deleted")
elif menu=="Edit Delete Sale":
    st.header("Delete Sale - Correct Mistake");st.dataframe(my_sales,use_container_width=True)
    if not my_sales.empty:
        labels=(my_sales["date"]+" - "+my_sales["product_name"]+" - GHc "+my_sales["amount"]).tolist();sel=st.selectbox("Select Sale to Delete",labels,key="del_sale_sel")
        if st.button("Delete This Sale",key="del_sale_btn"):
            alls=load(SALES,list(my_sales.columns));idx=my_sales.index[labels.index(sel)];alls=alls.drop(index=idx);save(alls,SALES);st.success("Sale deleted. Note: stock not returned automatically, adjust stock if needed.")
elif menu=="Product Expiry Dates":
    st.header("Product Expiry Dates");pn=st.text_input("Product Name",key="exp_prod");ed=st.date_input("Expiry Date",key="exp_date");qty=st.number_input("Quantity",min_value=0,step=1,key="exp_qty")
    if st.button("Save Expiry",key="exp_btn"):
        df=load(EXPIRY,["shop_name","product_name","expiry_date","quantity"]);df=pd.concat([df,pd.DataFrame([{"shop_name":my,"product_name":pn,"expiry_date":str(ed),"quantity":qty}])],ignore_index=True);save(df,EXPIRY);st.success("Expiry saved")
    df=load(EXPIRY,["shop_name","product_name","expiry_date","quantity"]);mine=df[df["shop_name"]==my] if not df.empty else df;st.dataframe(mine,use_container_width=True)
    if not mine.empty:
        soon=mine[pd.to_datetime(mine["expiry_date"],errors="coerce")<=pd.Timestamp(date.today()+timedelta(days=30))]
        if not soon.empty: st.warning("Expiring within 30 days:");st.dataframe(soon,use_container_width=True)
elif menu=="Reorder Alert":
    st.header("Reorder Alert");level=st.number_input("Alert when stock is at or below",min_value=0,value=5,step=1,key="reorder_level")
    low=my_products[pd.to_numeric(my_products["quantity"],errors="coerce")<=level] if not my_products.empty else my_products
    st.dataframe(low,use_container_width=True)
elif menu=="Customer Totals":
    st.header("Customer Totals")
    if not my_sales.empty and "customer_name" in my_sales:
        g=my_sales[my_sales["customer_name"]!=""].copy();g["amount_num"]=pd.to_numeric(g["amount"],errors="coerce");st.dataframe(g.groupby("customer_name")["amount_num"].agg(["count","sum"]).reset_index(),use_container_width=True)
    st.dataframe(my_debts,use_container_width=True)
elif menu=="Daily Cash Closing":
    st.header("Daily Cash Closing");today=my_sales[my_sales["date"]==str(date.today())] if not my_sales.empty else my_sales
    expected=pd.to_numeric(today["amount"],errors="coerce").sum() if not today.empty else 0;st.metric("Expected Sales Today GHc",f"{expected:,.2f}")
    counted=st.number_input("Cash Counted GHc",min_value=0.0,step=1.0,key="close_counted");st.metric("Difference GHc",f"{counted-expected:,.2f}")
    if st.button("Save Closing",key="close_btn"):
        df=load(CLOSING,["date","shop_name","expected","counted","difference"]);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"expected":expected,"counted":counted,"difference":counted-expected}])],ignore_index=True);save(df,CLOSING);st.success("Closing saved")
    df=load(CLOSING,["date","shop_name","expected","counted","difference"]);st.dataframe(df[df["shop_name"]==my],use_container_width=True)
elif menu=="Profit Per Product":
    st.header("Profit Per Product")
    if not my_products.empty:
        df=my_products.copy();df["profit_per_unit"]=pd.to_numeric(df["selling_price"],errors="coerce")-pd.to_numeric(df["cost_price"],errors="coerce");df["stock_profit"]=df["profit_per_unit"]*pd.to_numeric(df["quantity"],errors="coerce");st.dataframe(df,use_container_width=True)
elif menu=="Customers":
    st.header("Customers / Debtors List");st.dataframe(my_debts,use_container_width=True)
elif menu=="Payment Proof / Renew":
    st.header("Payment Proof / Renew EDWA");st.write("Pay MoMo 024 696 3816, submit transaction ID.");txn=st.text_input("MoMo Transaction ID",key="proof_txn");amt=st.number_input("Amount Paid GHc",min_value=1.0,step=1.0,key="proof_amt");ph=st.text_input("Phone Used to Pay",key="proof_phone")
    if st.button("Submit Payment Proof",key="proof_btn"):
        df=load(PROOF,["date","shop_name","amount","txn","phone"]);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"amount":amt,"txn":txn,"phone":ph}])],ignore_index=True);save(df,PROOF);st.success("Payment proof submitted.")
elif menu=="Send Message to Admin":
    st.header("Send Message to Admin");cat=st.selectbox("Category",["Suggestion","Problem","Payment / Renewal","Other"],key="msg_cat");msg=st.text_area("Message",key="msg_text")
    if st.button("Send Message",key="msg_btn"):
        df=load(FEEDBACK,["date","shop_name","category","message"]);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"category":cat,"message":msg}])],ignore_index=True);save(df,FEEDBACK);st.success("Message sent to admin.")
elif menu=="Download Reports":
    st.header("Download Reports")
    for label,df,fn in [("Sales",my_sales,"edwa_sales.csv"),("Products",my_products,"edwa_products.csv"),("Debtors",my_debts,"edwa_debtors.csv"),("Expenses",my_exp,"edwa_expenses.csv")]:
        if not df.empty: st.download_button(f"Download {label}",df.to_csv(index=False).encode(),fn,"text/csv",key=f"dl_{label}")
elif menu=="Change Password":
    st.header("Change My Password");old=st.text_input("Old Password",type="password",key="ch_old");new=st.text_input("New Password (8+ characters: big letter, small letter, number and sign)",type="password",key="ch_new");con=st.text_input("Confirm New Password",type="password",key="ch_con")
    if st.button("Change Password",key="ch_btn"):
        ph=row["owner_phone"]
        if row["owner_password"]!=hp(old,ph): st.error("Old password wrong")
        elif not strong(new): st.error("Too weak. Example Edwa2026@")
        elif new!=con: st.error("Passwords do not match")
        else: shops.loc[shops["shop_name"]==my,"owner_password"]=hp(new,ph);save(shops,SHOPS);st.success("Password changed")
