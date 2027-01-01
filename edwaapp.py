# EDWA VERSION 2.0
import streamlit as st, pandas as pd, os, hashlib, secrets, string, io
from datetime import date, timedelta, datetime
st.set_page_config(page_title="Edwa App",page_icon="🛒",layout="wide")
if "privacy" in st.query_params:
    st.title("EDWA Privacy Policy");st.write("EDWA helps shops record products, sales, stock, expenses, debts and payments. We collect shop name, owner name, phone number and records entered by the shop to operate the app and activate subscription. We do not sell personal data. Passwords are stored hashed. Users can contact DARFOS on WhatsApp +233246963816 to correct or delete their data. Payment by Mobile Money is confirmed by transaction ID entered by user.");st.stop()
SHOPS="shops.csv";PRODUCTS="products.csv";SALES="sales.csv";DEBTS="debts.csv";EXPENSES="expenses.csv";PAYMENTS_MADE="payments_made.csv";AUDIT="audit.csv";FEEDBACK="feedback.csv";PROOF="payment_proofs.csv"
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
def strong(p): return len(p)>=8 and any(c.isalpha() for c in p) and any(c.isdigit() for c in p)
def audit(s,a,d):
    df=load(AUDIT,["datetime","shop_name","action","details"]);df=pd.concat([df,pd.DataFrame([{"datetime":str(datetime.now()),"shop_name":s,"action":a,"details":d}])],ignore_index=True);save(df,AUDIT)
shops=load(SHOPS,["shop_name","owner_name","owner_phone","owner_password","recovery_code","expiry_date"])
products=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"])
sales=load(SALES,["date","shop_name","product_name","quantity","amount","payment_type","customer_name","cheque_number","transaction_id"])
debts=load(DEBTS,["date","shop_name","customer_name","customer_phone","product_name","amount_owed","amount_paid","balance","payment_method","cheque_number","transaction_id"])
expenses=load(EXPENSES,["date","shop_name","expense_name","amount","payment_method","cheque_number","transaction_id"])
payments_made=load(PAYMENTS_MADE,["date","shop_name","person_name","person_phone","reason","amount","payment_method","cheque_number","transaction_id"])
st.title("🛒 EDWA APP Version 2.0");st.subheader("Shop Record Book for Ghana");st.write("No book. Know your sales, stock and debtors.");st.divider()
if "admin_logged" not in st.session_state: st.session_state.admin_logged=False
if "tries" not in st.session_state: st.session_state.tries=0
if st.query_params.get("admin")=="1":
    st.header("🔐 Edwa Admin Panel")
    if not st.session_state.admin_logged:
        ap=st.text_input("Enter Admin Password",type="password",key="admin_pass")
        if st.button("Login",key="admin_btn"):
            admin_pw="edwa2026"
            try:
                if "ADMIN_PASSWORD" in st.secrets: admin_pw=str(st.secrets["ADMIN_PASSWORD"])
            except Exception: pass
            if ap==admin_pw: st.session_state.admin_logged=True;st.rerun()
            else: st.error("Wrong password")
    else:
        st.success("Welcome Admin")
        if st.button("Logout",key="admin_out"): st.session_state.admin_logged=False;st.rerun()
        st.dataframe(shops.drop(columns=["owner_password","recovery_code"]),use_container_width=True)
        if not shops.empty:
            s=st.selectbox("Select Shop",shops["shop_name"].tolist(),key="admin_shop")
            if st.button("Activate 30 Days",key="admin_act"):
                ex=str(date.today()+timedelta(days=30));shops.loc[shops["shop_name"]==s,"expiry_date"]=ex;save(shops,SHOPS);audit(s,"Admin Activate",ex);st.success(f"{s} activated until {ex}")
            npw=st.text_input("New Owner Password",type="password",key="admin_new")
            if st.button("Reset Password",key="admin_reset"):
                if not strong(npw): st.error("Use 8+ letters and numbers, e.g. Edwa2026")
                else:
                    ph=shops.loc[shops["shop_name"]==s,"owner_phone"].iloc[0];shops.loc[shops["shop_name"]==s,"owner_password"]=hp(npw,ph);save(shops,SHOPS);st.success("Password reset")
        st.header("Messages / Feedback");st.caption(f"Supabase connected: {SUPA is not None}")
        fdf=load(FEEDBACK,["date","shop_name","category","message"])
        if fdf.empty: st.info("No message yet.")
        else: st.dataframe(fdf.tail(100),use_container_width=True)
        st.header("Payment Proofs");pdf_=load(PROOF,["date","shop_name","amount","txn","phone"])
        if pdf_.empty: st.info("None yet.")
        else: st.dataframe(pdf_.tail(100),use_container_width=True)
        for label,df,fn in [("Shops",shops,"shops.csv"),("Products",products,"products.csv"),("Sales",sales,"sales.csv"),("Debts",debts,"debts.csv")]:
            if not df.empty: st.download_button(f"Download {label} Backup",df.to_csv(index=False).encode(),fn,"text/csv",key=f"bk_{label}")
    st.stop()
if "logged_shop" not in st.session_state: st.session_state.logged_shop=""
if st.session_state.logged_shop=="":
    tab1,tab2=st.tabs(["Shop Login","Create Shop"])
    with tab1:
        st.header("Shop Login");lp=st.text_input("Owner Phone Number",key="login_phone");lw=st.text_input("Owner Password",type="password",key="login_pass")
        if st.button("Login",key="login_btn"):
            if st.session_state.tries>=5: st.error("Too many wrong tries. Use Forgot Password or WhatsApp +233246963816")
            else:
                m=shops[(shops["owner_phone"]==lp)&(shops["owner_password"]==hp(lw,lp))]
                if m.empty: st.session_state.tries+=1;st.error(f"Wrong phone or password. Tries {st.session_state.tries}/5")
                else: st.session_state.tries=0;st.session_state.logged_shop=m.iloc[0]["shop_name"];audit(st.session_state.logged_shop,"Login",lp);st.rerun()
        st.divider();st.subheader("Forgot Password?")
        fp=st.text_input("Owner Phone Number",key="forgot_phone");rc=st.text_input("Recovery Code",key="forgot_code");npw=st.text_input("New Password (8+ letters and numbers)",type="password",key="forgot_new");cpw=st.text_input("Confirm New Password",type="password",key="forgot_confirm")
        if st.button("Reset My Password",key="forgot_btn"):
            m=shops[(shops["owner_phone"]==fp)&(shops["recovery_code"]==hp(rc.strip().upper(),fp))]
            if m.empty: st.error("Wrong phone or recovery code. WhatsApp admin +233246963816")
            elif not strong(npw): st.error("Password too weak. Example Edwa2026")
            elif npw!=cpw: st.error("Passwords do not match")
            else: shops.loc[shops["owner_phone"]==fp,"owner_password"]=hp(npw,fp);save(shops,SHOPS);st.success("Password reset. Login above.")
    with tab2:
        st.header("Create Your Shop");sn=st.text_input("Shop Name e.g. Ama Provision Shop",key="create_shop");on=st.text_input("Owner Name",key="create_owner");op=st.text_input("Owner Phone Number",key="create_phone")
        pw=st.text_input("Create Password (8+ letters and numbers, e.g. Edwa2026)",type="password",key="create_pass");cp=st.text_input("Confirm Password",type="password",key="create_confirm")
        if st.button("Create Shop - Start 3 Days Free Trial",key="create_btn"):
            if "" in [sn,on,op,pw]: st.error("Fill all boxes")
            elif not strong(pw): st.error("Password too weak. Example Edwa2026")
            elif pw!=cp: st.error("Passwords do not match")
            elif sn in shops["shop_name"].tolist(): st.error("Shop name already exists")
            elif op in shops["owner_phone"].tolist(): st.error("Phone already used")
            else:
                ex=str(date.today()+timedelta(days=3));rec="".join(secrets.choice(string.ascii_uppercase+string.digits) for _ in range(8))
                shops=pd.concat([shops,pd.DataFrame([{"shop_name":sn,"owner_name":on,"owner_phone":op,"owner_password":hp(pw,op),"recovery_code":hp(rec,op),"expiry_date":ex}])],ignore_index=True);save(shops,SHOPS);audit(sn,"Create Shop",op)
                st.success(f"Shop created. Trial ends {ex}. Go to Shop Login.");st.warning(f"Write Recovery Code now: {rec}")
    st.sidebar.info("Free Trial: 3 Days\nAfter trial: GHc 50 / month\nPay MoMo: 024 696 3816\nWhatsApp: +233246963816");st.stop()
my=st.session_state.logged_shop;row=shops[shops["shop_name"]==my].iloc[0]
st.sidebar.success(f"Shop: {my}");st.sidebar.write(f"Owner: {row['owner_name']}");st.sidebar.write(f"Expiry: {row['expiry_date']}")
if st.sidebar.button("Logout",key="out_btn"): st.session_state.logged_shop="";st.rerun()
try:
    if date.today()>pd.to_datetime(row["expiry_date"]).date(): st.error("Expired. Pay GHc 50 to MoMo 024 696 3816, WhatsApp +233246963816");st.stop()
except SystemExit: raise
except: pass
my_products=products[products["shop_name"]==my];my_sales=sales[sales["shop_name"]==my];my_debts=debts[debts["shop_name"]==my];my_exp=expenses[expenses["shop_name"]==my];my_pm=payments_made[payments_made["shop_name"]==my]
menu=st.selectbox("☰ Menu - Choose Option",["Home / Dashboard","Add Product / Stock","Record Sale","Credit / Debtors","Record Expense","Payment Made to People","Low Stock","Payment Proof / Renew","Send Message to Admin","Download Reports","Change Password"],key="menu")
st.sidebar.info("Pay MoMo: 024 696 3816\nWhatsApp: +233246963816")
if menu=="Home / Dashboard":
    st.header(f"Dashboard - {my}")
    _fs=load(SALES,["date","shop_name","product_name","quantity","amount","payment_type","customer_name","cheque_number","transaction_id"]);my_sales=_fs[_fs["shop_name"]==my]
    _fd=load(DEBTS,["date","shop_name","customer_name","customer_phone","product_name","amount_owed","amount_paid","balance","payment_method","cheque_number","transaction_id"]);my_debts=_fd[_fd["shop_name"]==my]
    _fe=load(EXPENSES,["date","shop_name","expense_name","amount","payment_method","cheque_number","transaction_id"]);my_exp=_fe[_fe["shop_name"]==my]
    _fp=load(PAYMENTS_MADE,["date","shop_name","person_name","person_phone","reason","amount","payment_method","cheque_number","transaction_id"]);my_pm=_fp[_fp["shop_name"]==my]
    today_sales=my_sales[my_sales["date"]==str(date.today())]
    ts=pd.to_numeric(today_sales["amount"],errors="coerce").sum() if not today_sales.empty else 0
    total=pd.to_numeric(my_sales["amount"],errors="coerce").sum() if not my_sales.empty else 0
    debt_total=pd.to_numeric(my_debts["balance"],errors="coerce").sum() if not my_debts.empty else 0
    exp_total=pd.to_numeric(my_exp["amount"],errors="coerce").sum() if not my_exp.empty else 0
    c1,c2,c3,c4=st.columns(4);c1.metric("Today Sales GHc",f"{ts:,.2f}");c2.metric("Total Sales GHc",f"{total:,.2f}");c3.metric("Debtors Owe GHc",f"{debt_total:,.2f}");c4.metric("Expenses GHc",f"{exp_total:,.2f}")
    pm_total=pd.to_numeric(my_pm["amount"],errors="coerce").sum() if not my_pm.empty else 0;st.write(f"**Payments Made to People: GHc {pm_total:,.2f}**");st.subheader("Recent Sales")
    if not my_sales.empty: st.dataframe(my_sales.tail(10),use_container_width=True)
    else: st.write("No sale yet.")
elif menu=="Add Product / Stock":
    st.header("Add Product / Stock");pn=st.text_input("Product Name e.g. Milo 400g",key="prod_name");cost=st.number_input("Cost Price GHc",min_value=0.0,step=1.0,key="prod_cost");sell=st.number_input("Selling Price GHc",min_value=0.0,step=1.0,key="prod_sell");qty=st.number_input("Quantity in Stock",min_value=0,step=1,key="prod_qty")
    if st.button("Save Product",key="prod_btn"):
        if pn=="": st.error("Type product name")
        else:
            allp=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"])
            mask=(allp["shop_name"]==my)&(allp["product_name"].str.lower().str.replace(" ","",regex=False)==pn.lower().replace(" ",""))
            if mask.any(): allp.loc[mask,"cost_price"]=str(cost);allp.loc[mask,"selling_price"]=str(sell);allp.loc[mask,"quantity"]=str(qty)
            else: allp=pd.concat([allp,pd.DataFrame([{"shop_name":my,"product_name":pn,"cost_price":cost,"selling_price":sell,"quantity":qty}])],ignore_index=True)
            save(allp,PRODUCTS);audit(my,"Add Product",pn);st.success(f"{pn} saved")
    st.dataframe(my_products,use_container_width=True)
elif menu=="Record Sale":
    st.header("Record Sale")
    fresh_p=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"]);fresh_p=fresh_p[fresh_p["shop_name"]==my]
    if fresh_p.empty: st.warning("Add product first")
    else:
        pn=st.selectbox("Select Product",fresh_p["product_name"].tolist(),key="sale_prod");prow=fresh_p[fresh_p["product_name"]==pn].iloc[-1]
        st.write(f"Selling Price: GHc {prow['selling_price']} | Stock left: {prow['quantity']}")
        qty=st.number_input("Quantity Sold",min_value=1,step=1,key="sale_qty");amt=float(prow["selling_price"] or 0)*qty;st.write(f"Total: GHc {amt:,.2f}")
        pay=st.selectbox("Payment Type",["Cash","MoMo","Cheque","Credit"],key="sale_pay");sale_chq=st.text_input("Cheque Number",key="sale_cheque") if pay=="Cheque" else "";sale_txn=st.text_input("MoMo Transaction ID",key="sale_txn") if pay=="MoMo" else "";cust=st.text_input("Customer Name (for credit)",key="sale_cust");cphone=st.text_input("Customer Phone (for credit)",key="sale_phone")
        if st.button("Save Sale",key="sale_btn"):
            if qty>float(prow["quantity"] or 0): st.error("Not enough stock")
            elif pay=="Credit" and cust=="": st.error("Type customer name for credit")
            elif pay=="Cheque" and sale_chq=="": st.error("Type cheque number")
            elif pay=="MoMo" and sale_txn=="": st.error("Type MoMo transaction ID")
            else:
                alls=load(SALES,["date","shop_name","product_name","quantity","amount","payment_type","customer_name","cheque_number","transaction_id"])
                alls=pd.concat([alls,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"product_name":pn,"quantity":qty,"amount":amt,"payment_type":pay,"customer_name":cust,"cheque_number":sale_chq,"transaction_id":sale_txn}])],ignore_index=True);save(alls,SALES)
                allp=load(PRODUCTS,["shop_name","product_name","cost_price","selling_price","quantity"]);mask=(allp["shop_name"]==my)&(allp["product_name"].str.lower().str.replace(" ","",regex=False)==pn.lower().replace(" ",""));allp.loc[mask,"quantity"]=str(float(prow["quantity"])-qty);save(allp,PRODUCTS)
                if pay=="Credit":
                    alld=load(DEBTS,["date","shop_name","customer_name","customer_phone","product_name","amount_owed","amount_paid","balance","payment_method","cheque_number","transaction_id"])
                    alld=pd.concat([alld,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"customer_name":cust,"customer_phone":cphone,"product_name":pn,"amount_owed":amt,"amount_paid":0,"balance":amt,"payment_method":"","cheque_number":"","transaction_id":""}])],ignore_index=True);save(alld,DEBTS)
                audit(my,"Record Sale",f"{pn} GHc {amt} {pay}");st.success(f"Sale saved GHc {amt:,.2f}")
elif menu=="Credit / Debtors":
    st.header("Credit / Debtors - Who Owes You")
    owing=my_debts[pd.to_numeric(my_debts["balance"],errors="coerce")>0] if not my_debts.empty else my_debts
    if owing.empty: st.success("Nobody owes you.")
    else:
        st.dataframe(owing,use_container_width=True)
        labels=(owing["customer_name"]+" - GHc "+owing["balance"]+" - "+owing["product_name"]).tolist();sel=st.selectbox("Select Debtor to Pay",labels,key="debt_sel");idx=owing.index[labels.index(sel)]
        paid_now=st.number_input("Amount Paid Now GHc",min_value=1.0,step=1.0,key="debt_paid");debt_method=st.selectbox("Payment Method",["Cash","MoMo","Cheque","Bank"],key="debt_method");debt_chq=st.text_input("Cheque Number",key="debt_cheque") if debt_method=="Cheque" else "";debt_txn=st.text_input("MoMo Transaction ID",key="debt_txn") if debt_method=="MoMo" else ""
        if st.button("Save Payment",key="debt_btn"):
            if debt_method=="Cheque" and debt_chq=="": st.error("Type cheque number");st.stop()
            if debt_method=="MoMo" and debt_txn=="": st.error("Type MoMo transaction ID");st.stop()
            alld=load(DEBTS,["date","shop_name","customer_name","customer_phone","product_name","amount_owed","amount_paid","balance","payment_method","cheque_number","transaction_id"])
            alld.loc[idx,"amount_paid"]=str(float(alld.loc[idx,"amount_paid"] or 0)+paid_now);alld.loc[idx,"balance"]=str(max(float(alld.loc[idx,"amount_owed"])-float(alld.loc[idx,"amount_paid"]),0));alld.loc[idx,"payment_method"]=debt_method;alld.loc[idx,"cheque_number"]=debt_chq;alld.loc[idx,"transaction_id"]=debt_txn;save(alld,DEBTS);audit(my,"Debtor Paid",sel+" "+debt_method+" "+debt_chq+" "+debt_txn);st.success("Payment saved")
        st.subheader("WhatsApp Reminder")
        for i,r in owing.iterrows():
            ph=str(r["customer_phone"]).strip()
            if ph:
                pi="233"+ph[1:] if ph.startswith("0") else ph;msg=f"Hello {r['customer_name']}, please remember your credit GHc {r['balance']} at {my}. Thank you."
                st.markdown(f"[{r['customer_name']} - GHc {r['balance']} - Send WhatsApp](https://wa.me/{pi}?text={msg.replace(' ','%20')})")
elif menu=="Record Expense":
    st.header("Record Expense");en=st.text_input("Expense Name e.g. Transport, Light Bill",key="exp_name");amt=st.number_input("Amount GHc",min_value=1.0,step=1.0,key="exp_amt");exp_method=st.selectbox("Payment Method",["Cash","MoMo","Cheque","Bank"],key="exp_method");exp_chq=st.text_input("Cheque Number",key="exp_cheque") if exp_method=="Cheque" else "";exp_txn=st.text_input("MoMo Transaction ID",key="exp_txn") if exp_method=="MoMo" else ""
    if st.button("Save Expense",key="exp_btn"):
        if en=="": st.error("Type expense name")
        elif exp_method=="Cheque" and exp_chq=="": st.error("Type cheque number")
        elif exp_method=="MoMo" and exp_txn=="": st.error("Type MoMo transaction ID")
        else:
            alle=load(EXPENSES,["date","shop_name","expense_name","amount","payment_method","cheque_number","transaction_id"]);alle=pd.concat([alle,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"expense_name":en,"amount":str(amt),"payment_method":exp_method,"cheque_number":exp_chq,"transaction_id":exp_txn}])],ignore_index=True);save(alle,EXPENSES);audit(my,"Expense",f"{en} GHc {amt} {exp_method} {exp_chq} {exp_txn}");st.success("Expense saved")
    fresh_e=load(EXPENSES,["date","shop_name","expense_name","amount","payment_method","cheque_number","transaction_id"]);st.dataframe(fresh_e[fresh_e["shop_name"]==my],use_container_width=True)
elif menu=="Payment Made to People":
    st.header("Payment Made to People");st.write("Supplier, worker, landlord, anybody you paid.")
    person=st.text_input("Person Name e.g. Kwame Supplier",key="pm_name");pphone=st.text_input("Person Phone",key="pm_phone")
    reason=st.selectbox("Reason",["Supplier Payment","Worker Salary","Rent","Transport Person","Loan Repayment","Other"],key="pm_reason")
    note=st.text_input("Note e.g. Milo goods, December salary",key="pm_note");amt=st.number_input("Amount Paid GHc",min_value=1.0,step=1.0,key="pm_amt")
    method=st.selectbox("Payment Method",["Cash","MoMo","Cheque","Bank"],key="pm_method");pm_chq=st.text_input("Cheque Number",key="pm_cheque") if method=="Cheque" else "";pm_txn=st.text_input("MoMo Transaction ID",key="pm_txn") if method=="MoMo" else ""
    if st.button("Save Payment Made",key="pm_btn"):
        if person=="": st.error("Type person name")
        elif method=="Cheque" and pm_chq=="": st.error("Type cheque number")
        elif method=="MoMo" and pm_txn=="": st.error("Type MoMo transaction ID")
        else:
            allpm=load(PAYMENTS_MADE,["date","shop_name","person_name","person_phone","reason","amount","payment_method","cheque_number","transaction_id"])
            allpm=pd.concat([allpm,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"person_name":person,"person_phone":pphone,"reason":reason+" - "+note,"amount":str(amt),"payment_method":method,"cheque_number":pm_chq,"transaction_id":pm_txn}])],ignore_index=True);save(allpm,PAYMENTS_MADE);audit(my,"Payment Made",f"{person} GHc {amt} {reason} {method} {pm_chq} {pm_txn}");st.success(f"Paid {person} GHc {amt:,.2f} saved")
    fresh_pm=load(PAYMENTS_MADE,["date","shop_name","person_name","person_phone","reason","amount","payment_method","cheque_number","transaction_id"]);fresh_pm=fresh_pm[fresh_pm["shop_name"]==my]
    if not fresh_pm.empty:
        st.metric("Total Payments Made GHc",f"{pd.to_numeric(fresh_pm['amount'],errors='coerce').sum():,.2f}");st.dataframe(fresh_pm,use_container_width=True)
elif menu=="Low Stock":
    st.header("Low Stock - Buy More")
    if my_products.empty: st.write("No product yet.")
    else:
        low=my_products[pd.to_numeric(my_products["quantity"],errors="coerce")<=5]
        if low.empty: st.success("Stock is fine. Nothing low.")
        else: st.warning("These are finishing (5 or less):");st.dataframe(low,use_container_width=True)
        st.subheader("All Stock");st.dataframe(my_products,use_container_width=True)
elif menu=="Payment Proof / Renew":
    st.header("Payment Proof / Renew EDWA");st.write("Pay to MoMo 024 696 3816, submit transaction ID.")
    txn=st.text_input("MoMo Transaction ID",key="proof_txn");amt=st.number_input("Amount Paid GHc",min_value=1.0,step=1.0,key="proof_amt");ph=st.text_input("Phone Used to Pay",key="proof_phone")
    if st.button("Submit Payment Proof",key="proof_btn"):
        df=load(PROOF,["date","shop_name","amount","txn","phone"]);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"amount":amt,"txn":txn,"phone":ph}])],ignore_index=True);save(df,PROOF);st.success("Payment proof submitted.")
elif menu=="Send Message to Admin":
    st.header("Send Message to Admin");cat=st.selectbox("Category",["Suggestion","Problem","Payment / Renewal","Other"],key="msg_cat");msg=st.text_area("Message",key="msg_text")
    if st.button("Send Message",key="msg_btn"):
        if not msg.strip(): st.error("Type message first.")
        else:
            df=load(FEEDBACK,["date","shop_name","category","message"]);df=pd.concat([df,pd.DataFrame([{"date":str(date.today()),"shop_name":my,"category":cat,"message":msg}])],ignore_index=True);save(df,FEEDBACK);st.success("Message sent to admin.")
elif menu=="Download Reports":
    st.header("Download Reports")
    for label,df,fn in [("Sales",my_sales,"edwa_sales.csv"),("Products",my_products,"edwa_products.csv"),("Debtors",my_debts,"edwa_debtors.csv"),("Expenses",my_exp,"edwa_expenses.csv"),("Payments Made",my_pm,"edwa_payments_made.csv")]:
        if not df.empty: st.download_button(f"Download {label}",df.to_csv(index=False).encode(),fn,"text/csv",key=f"dl_{label}")
elif menu=="Change Password":
    st.header("Change My Password");old=st.text_input("Old Password",type="password",key="ch_old");new=st.text_input("New Password (8+ letters and numbers)",type="password",key="ch_new");con=st.text_input("Confirm New Password",type="password",key="ch_con")
    if st.button("Change Password",key="ch_btn"):
        ph=row["owner_phone"]
        if row["owner_password"]!=hp(old,ph): st.error("Old password wrong")
        elif not strong(new): st.error("Too weak. Example Edwa2026")
        elif new!=con: st.error("Passwords do not match")
        else: shops.loc[shops["shop_name"]==my,"owner_password"]=hp(new,ph);save(shops,SHOPS);st.success("Password changed")
